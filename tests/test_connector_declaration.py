"""The connector declares its profile and what it serves (CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007)."""

from __future__ import annotations

import anyio
import pytest
from fastmcp import Client
from scion_sdk.connector._serve import build_server
from scion_sdk.manifest.connector_declaration import declaration_problems
from scion_sdk.manifest.connector_profile import profile_problems

from mealie_mcp.connector_declaration import DECLARATION, PROFILE

pytestmark = pytest.mark.spec("CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007")


def _served() -> dict[str, list[str]]:
    async def served() -> list:
        _, mcp = build_server("mealie_mcp", command_args=["--transport", "stdio"])
        async with Client(mcp) as client:
            return await client.list_tools()

    return {t.name: t.inputSchema for t in anyio.run(served)}


def test_the_declaration_names_only_what_the_connector_serves() -> None:
    served = {name: sorted(schema.get("properties", {})) for name, schema in _served().items()}
    assert declaration_problems(DECLARATION, served) == ()


def test_the_profile_covers_every_served_tool_exactly_once() -> None:
    served = {name: list(schema.get("required", [])) for name, schema in _served().items()}
    assert DECLARATION.profile == PROFILE
    assert profile_problems(PROFILE, served) == []
