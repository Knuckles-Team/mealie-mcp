#!/usr/bin/python
"""Sensitive-result marking and issuance audit for the token-bearing tools.

Spec row CONN-MEALIE-MCP-CONNECTOR-CONTENT-R023: the results of
``mealie_generate_token`` and ``mealie_create_invite_token`` carry a token or
a link that grants a sign-in or a sign-up. Both served tools mark their
result sensitive with the SDK secret-bearing declaration, so the value
reaches only the caller of that call, and the connector's audit record of an
issuance holds the token's length and a short digest only — never the value.
"""

import hashlib
import logging
from typing import Any

from scion_sdk.mcp._tool_surface_base import registered_tools
from scion_sdk.mcp.secret_redaction import secret_bearing_meta

#: The two served tools whose result carries a sign-in or a sign-up grant.
TOKEN_TOOLS: tuple[str, ...] = (
    "mealie_generate_token",
    "mealie_create_invite_token",
)

_logger = logging.getLogger("mealie_mcp.person_tools")

#: The declared secret-bearing field of the two tools' output schema.
TOKEN_FIELD = "token"

_TOKEN_PROPERTY: dict[str, Any] = {
    "type": "string",
    "description": (
        "The newly minted secret; it reaches only the caller of this call "
        "and is recorded as its length and digest only."
    ),
}


def mark_token_results_sensitive(mcp: Any) -> None:
    """Declare the token-bearing tools' results sensitive.

    Runs as the connector's ``verbose_register`` after the tool surface
    registers: each named tool gains the SDK secret-bearing metadata and the
    output-schema property the declaration is checked against, so the SDK
    redaction middleware keeps the value for the caller only and redacts it
    from every stored record.
    """
    registered = registered_tools(mcp)
    missing = [name for name in TOKEN_TOOLS if name not in registered]
    if missing:
        raise ValueError(
            f"the token tools {missing} are not registered; the sensitive "
            "marking of row R023 needs every one of them"
        )
    for name in TOKEN_TOOLS:
        tool = registered[name]
        meta = dict(tool.meta or {})
        meta.update(secret_bearing_meta(TOKEN_FIELD))
        tool.meta = meta
        schema = tool.output_schema
        if not isinstance(schema, dict):
            schema = {"type": "object"}
            tool.output_schema = schema
        properties = schema.get("properties")
        if not isinstance(properties, dict):
            properties = {}
            schema["properties"] = properties
        properties.setdefault(TOKEN_FIELD, dict(_TOKEN_PROPERTY))


def record_token_issuance(result: Any, *, purpose: str) -> None:
    """Audit one token issuance by length and digest, never by value.

    The issuance record the row asks for: the recorded arguments keep the
    user and the expiry (the SDK call record carries them), and the result
    is recorded here as its length and a short digest only. A result that
    carries no token records nothing.
    """
    if not isinstance(result, dict):
        return
    token = result.get(TOKEN_FIELD)
    if not isinstance(token, str) or not token:
        return
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]
    _logger.info(
        "token_issued",
        extra={
            "purpose": purpose,
            "token_length": len(token),
            "token_digest": digest,
        },
    )
