#!/usr/bin/python
"""The one declared effect mechanism of the connector (spec row R025).

Every write is declared, never guessed. At package import this module applies
the SDK ``destructive_operation`` declaration to every Api method whose own
declared HTTP verb is POST, PUT, PATCH or DELETE, and to the value-bearing
methods of :data:`VALUE_BEARING_METHODS`. The declarations live here, outside
the generated client files, so a regenerated client cannot drop one.

After registration :func:`register_tool_effects` — the connector's
``verbose_register`` — aligns the served surface with the declarations:

* a declared tool is served destructive: the SDK's verb-derived annotation
  would otherwise serve a declared GET-verb tool read-only with
  ``destructive_hint`` forced false, contradicting its declaration;
* a tool whose Api method returns a closed model serves that model's schema:
  the SDK keeps a model return hint as ``Any``, so the served
  ``output_schema`` would otherwise stay empty.

The served annotation follows the declaration, never the tool name.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import typing
from collections.abc import Callable
from typing import Any

from mcp.types import ToolAnnotations
from pydantic import BaseModel
from scion_sdk.mcp._tool_surface_base import registered_tools
from scion_sdk.mcp.destructive import destructive_operation, is_declared_destructive
from scion_sdk.mcp.method_tools import operation_verb

from mealie_mcp.person_tools import mark_token_results_sensitive

#: The write verbs the mechanism declares.
WRITE_VERBS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

# Row: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025 — the value-bearing methods the
# verb rule cannot reach: each is a GET whose result carries a token, a
# sign-in grant or a file-download grant. ``mealie_oauth_login`` starts the
# identity-provider exchange and ``mealie_oauth_callback`` returns the
# sign-in token (upstream ``MealieAuthToken``); ``mealie_refresh_token``
# exchanges a session token for a fresh one; ``mealie_get_invite_tokens``
# lists the live invitation tokens; ``mealie_get_exported_data_token``
# returns a signed file-download token (upstream ``create_file_token``).
# Each is declared destructive here — never by a name token — and served
# destructive by the alignment hook below.
VALUE_BEARING_METHODS: tuple[str, ...] = (
    "oauth_login",
    "oauth_callback",
    "refresh_token",
    "get_invite_tokens",
    "get_exported_data_token",
)


def _scan_api_methods() -> dict[str, Callable[..., Any]]:
    """Every public client method by name, the first definition winning.

    The scan is the served surface's own: the modules of ``mealie_mcp.api``,
    the classes each module defines, their public callables in declaration
    order. A served tool name names its method when the tool name is the
    method name or ends with ``_<method>``.
    """
    methods: dict[str, Callable[..., Any]] = {}
    api_package = importlib.import_module("mealie_mcp.api")
    for module_info in pkgutil.iter_modules(api_package.__path__):
        module = importlib.import_module(f"mealie_mcp.api.{module_info.name}")
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ != module.__name__:
                continue
            for name, method in vars(cls).items():
                if callable(method) and not name.startswith("_"):
                    methods.setdefault(name, method)
    return methods


#: The Api methods the declarations and the alignment hook act on.
API_METHODS: dict[str, Callable[..., Any]] = _scan_api_methods()


def _declare_every_write() -> None:
    """Apply the SDK declaration to every write method, once, at import.

    The verb is the method's own declared verb, resolved by the SDK's own
    precedence (manifest, ``__http_method__``, docstring verb line, the
    single verb the method body sends) — the same resolution the whole-repo
    effect check reads. A method whose verb cannot be resolved keeps no
    declaration from this loop; the hand-written composites carry their
    explicit declaration at their source.
    """
    for name, method in API_METHODS.items():
        try:
            verb = operation_verb(method)
        except Exception:
            verb = None
        if verb in WRITE_VERBS or name in VALUE_BEARING_METHODS:
            destructive_operation(method)


# Row: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025 — the one declaration loop:
# every write-verb method and every value-bearing method carries the SDK
# declaration from here, outside the generated client files.
_declare_every_write()


def _owner_method(tool_name: str) -> Callable[..., Any] | None:
    """The Api method a served tool name names, or None for a hand tool."""
    for name, method in API_METHODS.items():
        if tool_name == name or tool_name.endswith("_" + name):
            return method
    return None


def _serve_destructive(tool: Any, name: str) -> None:
    """Serve a declared tool destructive; the SDK's verb rule would not."""
    annotations = tool.annotations
    if (
        annotations is not None
        and annotations.read_only_hint is False
        and annotations.destructive_hint is True
    ):
        return
    tool.annotations = ToolAnnotations(
        title=(annotations.title if annotations is not None else None)
        or name.replace("_", " ").capitalize(),
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=None,
        open_world_hint=True,
    )


def _serve_closed_schema(tool: Any, method: Callable[..., Any] | None) -> None:
    """Serve a closed model's schema when its Api method returns one.

    A model whose schema forbids additional properties is the row's closed
    output model, and its schema is the wire shape the SDK's result coercer
    dumps, so the served ``output_schema`` carries it. An open-base model
    (the lifecycle's secret-safe base) keeps the SDK's default empty schema:
    the row's closed-schema guarantee is what this hook serves.
    """
    if method is None:
        return
    try:
        hint = typing.get_type_hints(method).get("return")
    except Exception:
        return
    if not (inspect.isclass(hint) and issubclass(hint, BaseModel)):
        return
    schema = hint.model_json_schema()
    if schema.get("additionalProperties") is False:
        tool.output_schema = schema


def register_tool_effects(mcp: Any) -> None:
    """The connector's ``verbose_register``: sensitive marking, then alignment.

    The SDK runs ``verbose_register`` last, after the whole tool surface
    registers: the token tools' sensitive marking of row R023 runs first,
    then every served tool is aligned with its declaration.
    """
    mark_token_results_sensitive(mcp)
    registered = registered_tools(mcp)
    for name in sorted(registered):
        tool = registered[name]
        method = _owner_method(name)
        served_fn = getattr(tool, "fn", None)
        declared = (method is not None and is_declared_destructive(method)) or (
            served_fn is not None and is_declared_destructive(served_fn)
        )
        if declared:
            _serve_destructive(tool, name)
        _serve_closed_schema(tool, method)
