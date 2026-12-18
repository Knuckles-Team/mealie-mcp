from scion_sdk.connector import Connector

from mealie_mcp.api_client import Api
from mealie_mcp.auth import get_client
from mealie_mcp.person_tools import mark_token_results_sensitive

#: Operations the SDK refuses to serve unless they declare the owner-approval
#: flag (SCION-SCM-R003.3): every non-read method whose name holds the
#: ``merge`` token.
OWNER_APPROVAL_OPERATIONS: tuple[str, ...] = (
    "put_foods_merge",
    "put_units_merge",
)

connector = Connector(
    verbose_targets=(
        {
            "client_cls": Api,
            "get_client": get_client,
            "manifest": [
                {"method": method, "owner_approval_required": True}
                for method in OWNER_APPROVAL_OPERATIONS
            ],
        },
    ),
    verbose_register=mark_token_results_sensitive,
    tools="mealie_mcp.mcp_server",
    instructions="mealie-mcp MCP Server — Mealie recipes, meal plans, shopping lists and household administration as typed per-operation tools.",
)
