"""The person's account lifecycle on the Mealie server.

Rows R021-R024 of the connector-content family: exact find, an ensure in a
named group and household with no exposed password, sensitive reset and
invitation tokens, and removal as the only way to end access. Every HTTP
interaction is mocked at the session boundary; no test reaches a live
service and no fixture carries a real credential.
"""

import asyncio
import hashlib
import json
import logging
import secrets
from unittest.mock import MagicMock, patch

import pytest
import requests
from fastmcp import Client, FastMCP
from scion_sdk.exceptions import RefusalError
from scion_sdk.mcp.method_tools import register_method_tools
from scion_sdk.mcp.secret_redaction import REDACTED, install

from mealie_mcp.api_client import Api
from mealie_mcp.person_tools import mark_token_results_sensitive

EMAIL = "person-one@example.test"
USER_ID = "11111111-1111-1111-1111-111111111111"


def _profile() -> MagicMock:
    profile = MagicMock()
    profile.configure_requests_session.side_effect = lambda session: session
    return profile


def _response(status: int = 200, body: bytes = b"{}") -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = body
    response.headers["Content-Type"] = "application/json"
    return response


class _Server:
    """A mocked Mealie server: scripted responses, every request recorded."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, str, dict]] = []
        self.script: list[requests.Response] = []

    def queue(self, status: int, body: bytes) -> None:
        self.script.append(_response(status, body))

    def handle(self, method: str, url: str, **kwargs) -> requests.Response:
        self.requests.append((method, url, kwargs))
        return self.script.pop(0)

    @property
    def writes(self) -> list[tuple[str, str, dict]]:
        return [
            recorded
            for recorded in self.requests
            if recorded[0] in {"POST", "PUT", "PATCH", "DELETE"}
        ]


@pytest.fixture
def server() -> _Server:
    return _Server()


@pytest.fixture
def fixture_token() -> str:
    """The mocked server's stand-in credential, minted at run time.

    The value is generated per test session, is stored nowhere in the
    tree and never leaves the mocked session boundary.
    """
    return secrets.token_hex(16)


@pytest.fixture
def client(server: _Server, fixture_token: str) -> Api:
    api = Api(
        base_url="https://service.example.invalid",
        token=fixture_token,
        tls_profile=_profile(),
    )
    with patch.object(api._session, "request", side_effect=server.handle):
        yield api


def _user_record(**overrides) -> dict:
    """One admin user-list record; the credential fields must never surface."""
    record = {
        "id": USER_ID,
        "username": "person-one",
        "fullName": "Person One",
        "email": EMAIL,
        "authMethod": "OIDC",
        "admin": False,
        "advanced": False,
        "group": "Group One",
        "groupId": "22222222-2222-2222-2222-222222222222",
        "groupSlug": "group-one",
        "household": "Household One",
        "householdId": "33333333-3333-3333-3333-333333333333",
        "householdSlug": "household-one",
        "password": "fixture-password-value",
        "password_hash": "fixture-hash-value",
        "reset_token": "fixture-reset-token-value",
    }
    record.update(overrides)
    return record


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R021
def test_find_user_is_exact_and_names_group_and_household(client, server):
    """An exact e-mail returns the user with group and household names, a
    fragment returns found false, and two users with one e-mail refuse the
    lookup."""
    server.queue(
        200,
        json.dumps({"items": [_user_record(email="Person-One@Example.TEST")]}).encode(),
    )
    result = client.find_user(email="person-one@EXAMPLE.test")
    assert result.found is True
    assert result.user.id == USER_ID
    assert result.user.username == "person-one"
    assert result.user.full_name == "Person One"
    assert result.user.group == "Group One"
    assert result.user.household == "Household One"
    assert result.user.is_administrator is False
    assert result.user.auth_method == "OIDC"

    method, url, kwargs = server.requests[0]
    assert method == "GET"
    assert url == "https://service.example.invalid/api/admin/users"
    assert kwargs["params"]["queryFilter"] == 'email = "person-one@example.test"'

    dumped = result.model_dump_json()
    assert "fixture-password-value" not in dumped
    assert "fixture-hash-value" not in dumped
    assert "fixture-reset-token-value" not in dumped

    server.queue(200, json.dumps({"items": [_user_record()]}).encode())
    fragment = client.find_user(email="person-one")
    assert fragment.found is False

    server.queue(200, json.dumps({"items": [_user_record()]}).encode())
    by_name = client.find_user(username="person-one")
    assert by_name.found is True
    assert by_name.user.username == "person-one"

    ambiguous = [
        _user_record(),
        _user_record(
            id="44444444-4444-4444-4444-444444444444",
            username="person-one-alt",
            email=EMAIL,
        ),
    ]
    server.queue(200, json.dumps({"items": ambiguous}).encode())
    with pytest.raises(RefusalError) as refused:
        client.find_user(email=EMAIL)
    assert refused.value.reason == "USER_LOOKUP_AMBIGUOUS"

    before = len(server.requests)
    with pytest.raises(RefusalError) as refused:
        client.find_user()
    assert refused.value.reason == "INVALID_INPUT"
    with pytest.raises(RefusalError) as refused:
        client.find_user(email=EMAIL, username="person-one")
    assert refused.value.reason == "INVALID_INPUT"
    assert len(server.requests) == before


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R022
def test_ensure_user_creates_once_without_administrator_or_exposed_password(
    client, server, caplog
):
    """The recorded create request carries the named group and household,
    no administrator flag and a generated password that no result, log or
    audit record holds; a repeat reports ``unchanged`` and sends no write."""
    caplog.set_level(logging.DEBUG)
    server.queue(200, json.dumps({"items": []}).encode())
    server.queue(
        200,
        json.dumps({"items": [{"name": "Group One", "slug": "group-one"}]}).encode(),
    )
    server.queue(
        200,
        json.dumps(
            {"items": [{"name": "Household One", "slug": "household-one"}]}
        ).encode(),
    )
    server.queue(200, json.dumps(_user_record()).encode())
    result = client.ensure_user(
        username="person-one",
        email=EMAIL,
        full_name="Person One",
        group="Group One",
        household="Household One",
        auth_method="oidc",
    )
    assert result.status == "created"
    assert result.user.username == "person-one"
    assert result.user.group == "Group One"
    assert result.user.household == "Household One"
    assert result.user.is_administrator is False
    assert result.user.auth_method == "OIDC"

    posted = [recorded for recorded in server.requests if recorded[0] == "POST"]
    assert len(posted) == 1
    body = posted[0][2]["json"]
    password = body["password"]
    assert len(password) >= 20
    assert body["username"] == "person-one"
    assert body["email"] == EMAIL
    assert body["fullName"] == "Person One"
    assert body["authMethod"] == "OIDC"
    assert body["admin"] is False
    assert body["advanced"] is False
    assert body["canInvite"] is False
    assert body["canManage"] is False
    assert body["canManageHousehold"] is False
    assert body["canOrganize"] is False
    assert body["group"] == "Group One"
    assert body["household"] == "Household One"

    dumped = result.model_dump_json()
    assert password not in dumped
    assert "password" not in dumped
    assert password not in caplog.text
    for _method, url, kwargs in server.requests:
        assert password not in url
        assert password not in json.dumps(kwargs.get("params") or {})
        assert password not in json.dumps(kwargs.get("headers") or {})

    server.queue(200, json.dumps({"items": [_user_record()]}).encode())
    writes_before = len(server.writes)
    second = client.ensure_user(
        username="person-one",
        email=EMAIL,
        full_name="Person One",
        group="Group One",
        household="Household One",
    )
    assert second.status == "unchanged"
    assert len(server.writes) == writes_before

    requests_before = len(server.requests)
    with pytest.raises(RefusalError) as refused:
        client.ensure_user(
            username="person-one",
            email=EMAIL,
            full_name="Person One",
            group="Group One",
            household="Household One",
            auth_method="saml",
        )
    assert refused.value.reason == "INVALID_INPUT"
    assert len(server.requests) == requests_before

    server.queue(200, json.dumps({"items": [_user_record(admin=True)]}).encode())
    with pytest.raises(RefusalError) as refused:
        client.ensure_user(
            username="person-one",
            email=EMAIL,
            full_name="Person One",
            group="Group One",
            household="Household One",
        )
    assert refused.value.reason == "ADMIN_NOT_ALLOWED"

    server.queue(200, json.dumps({"items": []}).encode())
    server.queue(
        200,
        json.dumps({"items": [{"name": "Group One", "slug": "group-one"}]}).encode(),
    )
    with pytest.raises(RefusalError) as refused:
        client.ensure_user(
            username="person-one",
            email=EMAIL,
            full_name="Person One",
            group="Group Ghost",
            household="Household One",
        )
    assert refused.value.reason == "GROUP_NOT_FOUND"
    assert len(server.writes) == writes_before


class ServedLifecycle:
    """The lifecycle methods as the served surface carries them."""

    find_user = Api.find_user
    ensure_user = Api.ensure_user


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R022
async def test_unapproved_ensure_user_changes_nothing():
    """The served write tool asks first: an unapproved call is refused and
    changes nothing upstream, while an approved call and the read proceed."""
    upstream = MagicMock()
    upstream.ensure_user.return_value = {"status": "created"}
    upstream.find_user.return_value = {"found": True}
    mcp = FastMCP("mealie-lifecycle-test")
    register_method_tools(mcp, ServedLifecycle, lambda: upstream, prefix="mealie")
    async with Client(mcp) as served:
        unapproved = await served.call_tool(
            "mealie_ensure_user",
            {
                "username": "person-one",
                "email": EMAIL,
                "full_name": "Person One",
                "group": "Group One",
                "household": "Household One",
            },
        )
        assert unapproved.data["cancelled"] is True
        assert upstream.ensure_user.called is False

        approved = await served.call_tool(
            "mealie_ensure_user",
            {
                "username": "person-one",
                "email": EMAIL,
                "full_name": "Person One",
                "group": "Group One",
                "household": "Household One",
                "confirm": True,
            },
        )
        assert upstream.ensure_user.called is True
        assert approved.data["status"] == "created"

        read = await served.call_tool("mealie_find_user", {"email": EMAIL})
        assert upstream.find_user.called is True
        assert read.data["found"] is True


class ServedTokenTools:
    """The two token tools as the served surface carries them."""

    generate_token = Api.generate_token
    create_invite_token = Api.create_invite_token


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R023
def test_token_results_are_sensitive_and_never_recorded(client, server, caplog):
    """The two token tools mark their result sensitive on the served
    surface; a call delivers the token to its caller only, and the audit
    record, the log and the trace hold its length and digest, never the
    token."""
    reset_token = secrets.token_urlsafe(32)
    invite_token = secrets.token_urlsafe(32)

    # The marking plus the SDK middleware on a bare server: the call
    # records its audit line and its tool_call trace. (The real served
    # surface is checked last: building it resets the logging capture.)
    caplog.set_level(logging.DEBUG)
    mcp = FastMCP("mealie-token-test")
    register_method_tools(mcp, ServedTokenTools, lambda: client, prefix="mealie")
    mark_token_results_sensitive(mcp)
    install(mcp)

    def holds(record: logging.LogRecord, needle: str) -> bool:
        if needle in record.getMessage():
            return True
        return any(needle in str(value) for value in vars(record).values())

    async def run_calls():
        async with Client(mcp) as served_client:
            server.queue(200, json.dumps({"token": reset_token}).encode())
            reset = await served_client.call_tool(
                "mealie_generate_token",
                {"data": {"email": EMAIL, "expiresIn": 3600}, "confirm": True},
            )
            server.queue(
                200, json.dumps({"token": invite_token, "usesLeft": 5}).encode()
            )
            invited = await served_client.call_tool(
                "mealie_create_invite_token",
                {"data": {"email": EMAIL, "role": 1}, "confirm": True},
            )
            return reset, invited

    reset, invited = asyncio.run(run_calls())

    # The token reaches the caller of that call, and only that caller.
    assert reset.structured_content["token"] == reset_token
    assert invited.structured_content["token"] == invite_token
    assert invited.structured_content["usesLeft"] == 5

    records = caplog.records
    assert not any(holds(record, reset_token) for record in records)
    assert not any(holds(record, invite_token) for record in records)

    # The audit record holds the length and a short digest only.
    issued = {
        getattr(record, "purpose", None): record
        for record in records
        if getattr(record, "purpose", None)
    }
    reset_audit = issued["password-reset"]
    assert reset_audit.token_length == len(reset_token)
    assert (
        reset_audit.token_digest
        == hashlib.sha256(reset_token.encode("utf-8")).hexdigest()[:16]
    )
    invite_audit = issued["household-invitation"]
    assert invite_audit.token_length == len(invite_token)
    assert (
        invite_audit.token_digest
        == hashlib.sha256(invite_token.encode("utf-8")).hexdigest()[:16]
    )

    # The recorded arguments keep the user and the expiry; the recorded
    # result holds the redaction marker, never the token.
    calls = [
        record
        for record in records
        if getattr(record, "tool", None) == "mealie_generate_token"
    ]
    assert len(calls) == 1
    arguments = calls[0].arguments
    assert arguments["data"]["email"] == EMAIL
    assert arguments["data"]["expiresIn"] == 3600
    assert calls[0].result["token"] == REDACTED

    # The real declaration: the connector's verbose_register marks both
    # tools sensitive on the served surface, and the SDK stamps the
    # declared field against the output schema at build.
    from scion_sdk.connector import build_server

    served = build_server("mealie_mcp", command_args=[])[1]
    listed = asyncio.run(served.list_tools(run_middleware=False))
    by_name = {tool.name: tool for tool in listed}
    for name in ("mealie_generate_token", "mealie_create_invite_token"):
        tool = by_name[name]
        assert tool.meta["returnsSecret"] is True
        assert tool.meta["secretFields"] == ["token"]
        assert "token" in tool.output_schema["properties"]


class ServedRemoval:
    """The removal method as the served surface carries it."""

    remove_user = Api.remove_user


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024
def test_remove_user_refuses_administrator_and_keeps_household_data(client, server):
    """Removing an administrator refuses ``ADMIN_REMOVAL_REFUSED``; removing
    a user sends one delete and reports its household; a repeat reports
    ``unchanged``. The household's own records are never touched: the only
    DELETE the removal issues names the user account, so the household's
    recipes, meal plans and lists stay."""
    caller = {"id": "99999999-9999-9999-9999-999999999999", "username": "caller-one"}

    # An administrator is refused, and the refusal sends no delete.
    server.queue(200, json.dumps(_user_record(admin=True)).encode())
    server.queue(200, json.dumps(caller).encode())
    with pytest.raises(RefusalError) as refused:
        client.remove_user(user_id=USER_ID)
    assert refused.value.reason == "ADMIN_REMOVAL_REFUSED"
    assert server.writes == []

    # The caller's own account is refused too.
    server.queue(200, json.dumps(_user_record()).encode())
    server.queue(200, json.dumps({"id": USER_ID, "username": "person-one"}).encode())
    with pytest.raises(RefusalError) as refused:
        client.remove_user(user_id=USER_ID)
    assert refused.value.reason == "ADMIN_REMOVAL_REFUSED"
    assert server.writes == []

    # An empty id and an id that names no user refuse before any request.
    requests_before = len(server.requests)
    with pytest.raises(RefusalError) as refused:
        client.remove_user(user_id="   ")
    assert refused.value.reason == "INVALID_INPUT"
    with pytest.raises(RefusalError) as refused:
        client.remove_user(user_id="not-a-user-id")
    assert refused.value.reason == "USER_NOT_FOUND"
    assert len(server.requests) == requests_before

    # The removal itself: one delete, the household reported, and nothing
    # else upstream touched.
    server.queue(200, json.dumps(_user_record()).encode())
    server.queue(200, json.dumps(caller).encode())
    server.queue(204, b"")
    result = client.remove_user(user_id=USER_ID)
    assert result.status == "removed"
    assert result.user_id == USER_ID
    assert result.username == "person-one"
    assert result.household == "Household One"
    deletes = [recorded for recorded in server.requests if recorded[0] == "DELETE"]
    assert len(deletes) == 1
    assert (
        deletes[0][1]
        == f"https://service.example.invalid/api/admin/users/{USER_ID}"
    )
    for _method, url, _kwargs in server.requests:
        assert url in (
            f"https://service.example.invalid/api/admin/users/{USER_ID}",
            "https://service.example.invalid/api/users/self",
        )

    # A repeat reports unchanged and sends no delete.
    writes_before = len(server.writes)
    server.queue(404, b"{}")
    repeat = client.remove_user(user_id=USER_ID)
    assert repeat.status == "unchanged"
    assert len(server.writes) == writes_before


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024
async def test_unapproved_remove_user_changes_nothing():
    """The served destructive tool asks first: an unapproved call is refused
    and changes nothing upstream, while the approved call removes."""
    upstream = MagicMock()
    upstream.remove_user.return_value = {"status": "removed"}
    mcp = FastMCP("mealie-removal-test")
    register_method_tools(mcp, ServedRemoval, lambda: upstream, prefix="mealie")
    async with Client(mcp) as served:
        unapproved = await served.call_tool(
            "mealie_remove_user", {"user_id": USER_ID}
        )
        assert unapproved.data["cancelled"] is True
        assert upstream.remove_user.called is False

        approved = await served.call_tool(
            "mealie_remove_user",
            {"user_id": USER_ID, "confirm": True},
        )
        assert upstream.remove_user.called is True
        assert approved.data["status"] == "removed"


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R023
async def test_unapproved_token_calls_change_nothing():
    """The declared effect gates both token tools: an unapproved call is
    refused and mints no token upstream, while the approved call delivers
    its value to its caller."""
    upstream = MagicMock()
    upstream.generate_token.return_value = {"token": "fixture-reset-token"}
    upstream.create_invite_token.return_value = {"token": "fixture-invite-token"}
    mcp = FastMCP("mealie-token-gate-test")
    register_method_tools(mcp, ServedTokenTools, lambda: upstream, prefix="mealie")
    async with Client(mcp) as served:
        unapproved = await served.call_tool(
            "mealie_generate_token", {"data": {"email": EMAIL, "expiresIn": 3600}}
        )
        assert unapproved.data["cancelled"] is True
        assert upstream.generate_token.called is False

        unapproved_invite = await served.call_tool(
            "mealie_create_invite_token", {"data": {"email": EMAIL, "role": 1}}
        )
        assert unapproved_invite.data["cancelled"] is True
        assert upstream.create_invite_token.called is False

        approved = await served.call_tool(
            "mealie_generate_token",
            {"data": {"email": EMAIL, "expiresIn": 3600}, "confirm": True},
        )
        assert upstream.generate_token.called is True
        assert approved.data["token"] == "fixture-reset-token"


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024, CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025
def test_the_served_lifecycle_tools_carry_their_declared_effects():
    """The effect table of the whole served surface, checked on the real
    served surface built offline: every write is served destructive by its
    explicit declaration — the one mechanism in mealie_mcp.tool_effects and
    the declarations at their sources — never by the SDK's name or verb
    tokens alone, and every read is served read-only. The table is keyed by
    served name over every served tool, so a tool that loses its
    declaration, a regenerated client that drops a write, or a new tool
    without a declared effect fails here; the two configuration reads also
    serve their closed models."""
    from scion_sdk.connector import build_server
    from scion_sdk.mcp._tool_surface_base import registered_tools
    from scion_sdk.mcp.destructive import is_declared_destructive

    from mealie_mcp.config_models import (
        AppConfigurationStatus,
        EmailConfigurationReadiness,
    )
    from mealie_mcp.tool_effects import API_METHODS

    # The independent second source: every served tool and the effect it
    # must serve, keyed by served name. It equals the served surface set
    # exactly, so a tool appears, disappears or changes effect loudly.
    effects = {
        "mealie_add_favorite": "write",
        "mealie_add_recipe_ingredients_to_list": "write",
        "mealie_add_single_recipe_ingredients_to_list": "write",
        "mealie_bulk_categorize_recipes": "write",
        "mealie_bulk_delete_recipes": "write",
        "mealie_bulk_export_recipes": "write",
        "mealie_bulk_settings_recipes": "write",
        "mealie_bulk_tag_recipes": "write",
        "mealie_check_app_config": "read",
        "mealie_check_email_config": "read",
        "mealie_clean_images": "write",
        "mealie_clean_recipe_folders": "write",
        "mealie_clean_temp": "write",
        "mealie_create": "write",
        "mealie_create_invite_token": "write",
        "mealie_create_random_meal": "write",
        "mealie_create_recipe_from_html_or_json": "write",
        "mealie_create_recipe_from_image": "write",
        "mealie_create_recipe_from_zip": "write",
        "mealie_debug_openai": "write",
        "mealie_delete": "write",
        "mealie_delete_admin_backups_file_name": "write",
        "mealie_delete_admin_groups_item_id": "write",
        "mealie_delete_admin_households_item_id": "write",
        "mealie_delete_admin_users_item_id": "write",
        "mealie_delete_foods_item_id": "write",
        "mealie_delete_groups_labels_item_id": "write",
        "mealie_delete_groups_reports_item_id": "write",
        "mealie_delete_households_cookbooks_item_id": "write",
        "mealie_delete_households_events_notifications_item_id": "write",
        "mealie_delete_households_mealplans_item_id": "write",
        "mealie_delete_households_mealplans_rules_item_id": "write",
        "mealie_delete_households_recipe_actions_item_id": "write",
        "mealie_delete_households_shopping_items": "write",
        "mealie_delete_households_shopping_items_item_id": "write",
        "mealie_delete_households_shopping_lists_item_id": "write",
        "mealie_delete_households_webhooks_item_id": "write",
        "mealie_delete_organizers_categories_item_id": "write",
        "mealie_delete_organizers_tools_item_id": "write",
        "mealie_delete_recipe_image": "write",
        "mealie_delete_recipe_tag": "write",
        "mealie_delete_recipes_slug": "write",
        "mealie_delete_recipes_timeline_events_item_id": "write",
        "mealie_delete_shared_recipes_item_id": "write",
        "mealie_delete_units_item_id": "write",
        "mealie_download_file": "read",
        "mealie_duplicate_one": "write",
        "mealie_email_invitation": "write",
        "mealie_ensure_user": "write",
        "mealie_find_user": "read",
        "mealie_forgot_password": "write",
        "mealie_generate_token": "write",
        "mealie_get_admin_backups": "read",
        "mealie_get_admin_backups_file_name": "read",
        "mealie_get_admin_groups": "read",
        "mealie_get_admin_groups_item_id": "read",
        "mealie_get_admin_households": "read",
        "mealie_get_admin_households_item_id": "read",
        "mealie_get_admin_users": "read",
        "mealie_get_admin_users_item_id": "read",
        "mealie_get_all_empty": "read",
        "mealie_get_all_households": "read",
        "mealie_get_app_info": "read",
        "mealie_get_app_statistics": "read",
        "mealie_get_app_theme": "read",
        "mealie_get_comments": "read",
        "mealie_get_comments_item_id": "read",
        "mealie_get_empty_tags": "read",
        "mealie_get_explore_groups_group_slug_cookbooks": "read",
        "mealie_get_explore_groups_group_slug_cookbooks_item_id": "read",
        "mealie_get_explore_groups_group_slug_foods": "read",
        "mealie_get_explore_groups_group_slug_foods_item_id": "read",
        "mealie_get_explore_groups_group_slug_households": "read",
        "mealie_get_explore_groups_group_slug_organizers_categories": "read",
        "mealie_get_explore_groups_group_slug_organizers_categories_item_id": "read",
        "mealie_get_explore_groups_group_slug_organizers_tags": "read",
        "mealie_get_explore_groups_group_slug_organizers_tags_item_id": "read",
        "mealie_get_explore_groups_group_slug_organizers_tools": "read",
        "mealie_get_explore_groups_group_slug_organizers_tools_item_id": "read",
        "mealie_get_explore_groups_group_slug_recipes": "read",
        "mealie_get_explore_groups_group_slug_recipes_suggestions": "read",
        "mealie_get_exported_data": "read",
        "mealie_get_exported_data_token": "write",
        "mealie_get_favorites": "read",
        "mealie_get_foods": "read",
        "mealie_get_foods_item_id": "read",
        "mealie_get_group_member": "read",
        "mealie_get_group_members": "read",
        "mealie_get_group_preferences": "read",
        "mealie_get_groups_labels": "read",
        "mealie_get_groups_labels_item_id": "read",
        "mealie_get_groups_reports": "read",
        "mealie_get_groups_reports_item_id": "read",
        "mealie_get_household": "read",
        "mealie_get_household_members": "read",
        "mealie_get_household_preferences": "read",
        "mealie_get_household_recipe": "read",
        "mealie_get_households_cookbooks": "read",
        "mealie_get_households_cookbooks_item_id": "read",
        "mealie_get_households_events_notifications": "read",
        "mealie_get_households_events_notifications_item_id": "read",
        "mealie_get_households_mealplans": "read",
        "mealie_get_households_mealplans_item_id": "read",
        "mealie_get_households_mealplans_rules": "read",
        "mealie_get_households_mealplans_rules_item_id": "read",
        "mealie_get_households_recipe_actions": "read",
        "mealie_get_households_recipe_actions_item_id": "read",
        "mealie_get_households_shopping_items": "read",
        "mealie_get_households_shopping_items_item_id": "read",
        "mealie_get_households_shopping_lists": "read",
        "mealie_get_households_shopping_lists_item_id": "read",
        "mealie_get_households_webhooks": "read",
        "mealie_get_households_webhooks_item_id": "read",
        "mealie_get_invite_tokens": "write",
        "mealie_get_logged_in_user": "read",
        "mealie_get_logged_in_user_favorites": "read",
        "mealie_get_logged_in_user_group": "read",
        "mealie_get_logged_in_user_household": "read",
        "mealie_get_logged_in_user_rating_for_recipe": "read",
        "mealie_get_logged_in_user_ratings": "read",
        "mealie_get_maintenance_summary": "read",
        "mealie_get_one_household": "read",
        "mealie_get_organizers_categories": "read",
        "mealie_get_organizers_categories_item_id": "read",
        "mealie_get_organizers_categories_slug_category_slug": "read",
        "mealie_get_organizers_tags": "read",
        "mealie_get_organizers_tags_item_id": "read",
        "mealie_get_organizers_tags_slug_tag_slug": "read",
        "mealie_get_organizers_tools": "read",
        "mealie_get_organizers_tools_item_id": "read",
        "mealie_get_organizers_tools_slug_tool_slug": "read",
        "mealie_get_ratings": "read",
        "mealie_get_recipe": "read",
        "mealie_get_recipe_as_format": "read",
        "mealie_get_recipe_asset": "read",
        "mealie_get_recipe_comments": "read",
        "mealie_get_recipe_formats_and_templates": "read",
        "mealie_get_recipe_img": "read",
        "mealie_get_recipe_timeline_event_img": "read",
        "mealie_get_recipes": "read",
        "mealie_get_recipes_slug": "read",
        "mealie_get_recipes_suggestions": "read",
        "mealie_get_recipes_timeline_events": "read",
        "mealie_get_recipes_timeline_events_item_id": "read",
        "mealie_get_shared_recipe": "read",
        "mealie_get_shared_recipe_as_zip": "read",
        "mealie_get_shared_recipes": "read",
        "mealie_get_shared_recipes_item_id": "read",
        "mealie_get_startup_info": "read",
        "mealie_get_statistics": "read",
        "mealie_get_storage": "read",
        "mealie_get_storage_details": "read",
        "mealie_get_todays_meals": "read",
        "mealie_get_token": "write",
        "mealie_get_units": "read",
        "mealie_get_units_item_id": "read",
        "mealie_get_user_image": "read",
        "mealie_get_validation_text": "read",
        "mealie_import_one": "write",
        "mealie_ingest_recipes": "read",
        "mealie_logout": "write",
        "mealie_oauth_callback": "write",
        "mealie_oauth_login": "write",
        "mealie_parse_ingredient": "write",
        "mealie_parse_ingredients": "write",
        "mealie_parse_recipe_url": "write",
        "mealie_parse_recipe_url_bulk": "write",
        "mealie_patch_many": "write",
        "mealie_patch_one": "write",
        "mealie_post_admin_backups": "write",
        "mealie_post_admin_groups": "write",
        "mealie_post_admin_households": "write",
        "mealie_post_admin_users": "write",
        "mealie_post_comments": "write",
        "mealie_post_foods": "write",
        "mealie_post_groups_labels": "write",
        "mealie_post_households_cookbooks": "write",
        "mealie_post_households_events_notifications": "write",
        "mealie_post_households_mealplans": "write",
        "mealie_post_households_mealplans_rules": "write",
        "mealie_post_households_recipe_actions": "write",
        "mealie_post_households_shopping_items": "write",
        "mealie_post_households_shopping_items_create_bulk": "write",
        "mealie_post_households_shopping_lists": "write",
        "mealie_post_households_webhooks": "write",
        "mealie_post_organizers_categories": "write",
        "mealie_post_organizers_tags": "write",
        "mealie_post_organizers_tools": "write",
        "mealie_post_parser_ingredient": "write",
        "mealie_post_recipes": "write",
        "mealie_post_recipes_timeline_events": "write",
        "mealie_post_shared_recipes": "write",
        "mealie_post_units": "write",
        "mealie_purge_export_data": "write",
        "mealie_put_admin_groups_item_id": "write",
        "mealie_put_admin_households_item_id": "write",
        "mealie_put_admin_users_item_id": "write",
        "mealie_put_comments_item_id": "write",
        "mealie_put_foods_item_id": "write",
        "mealie_put_foods_merge": "write",
        "mealie_put_groups_labels_item_id": "write",
        "mealie_put_households_cookbooks": "write",
        "mealie_put_households_cookbooks_item_id": "write",
        "mealie_put_households_events_notifications_item_id": "write",
        "mealie_put_households_mealplans_item_id": "write",
        "mealie_put_households_mealplans_rules_item_id": "write",
        "mealie_put_households_recipe_actions_item_id": "write",
        "mealie_put_households_shopping_items": "write",
        "mealie_put_households_shopping_items_item_id": "write",
        "mealie_put_households_shopping_lists_item_id": "write",
        "mealie_put_households_webhooks_item_id": "write",
        "mealie_put_organizers_categories_item_id": "write",
        "mealie_put_organizers_tags_item_id": "write",
        "mealie_put_organizers_tools_item_id": "write",
        "mealie_put_recipes": "write",
        "mealie_put_recipes_slug": "write",
        "mealie_put_recipes_timeline_events_item_id": "write",
        "mealie_put_units_item_id": "write",
        "mealie_put_units_merge": "write",
        "mealie_recipe_create": "write",
        "mealie_recipe_food_create": "write",
        "mealie_recipe_foods": "read",
        "mealie_recipe_patch": "write",
        "mealie_recipe_unit_create": "write",
        "mealie_recipe_units": "read",
        "mealie_recipe_update": "write",
        "mealie_refresh_token": "write",
        "mealie_register_new_user": "write",
        "mealie_remove_favorite": "write",
        "mealie_remove_recipe_ingredients_from_list": "write",
        "mealie_remove_user": "write",
        "mealie_rerun_webhooks": "write",
        "mealie_reset_password": "write",
        "mealie_scrape_image_url": "write",
        "mealie_seed_foods": "write",
        "mealie_seed_labels": "write",
        "mealie_seed_units": "write",
        "mealie_send_test_email": "write",
        "mealie_set_member_permissions": "write",
        "mealie_set_rating": "write",
        "mealie_start_data_migration": "write",
        "mealie_test_notification": "write",
        "mealie_test_one": "write",
        "mealie_test_parse_recipe_url": "write",
        "mealie_trigger_action": "write",
        "mealie_unlock_users": "write",
        "mealie_update_event_image": "write",
        "mealie_update_group_preferences": "write",
        "mealie_update_household_preferences": "write",
        "mealie_update_label_settings": "write",
        "mealie_update_last_made": "write",
        "mealie_update_password": "write",
        "mealie_update_recipe_image": "write",
        "mealie_update_user": "write",
        "mealie_update_user_image": "write",
        "mealie_upload_one": "write",
        "mealie_upload_recipe_asset": "write",
}

    def owner_method(tool_name: str):
        """The Api method a served tool name names; None for a hand tool."""
        for name, method in API_METHODS.items():
            if tool_name == name or tool_name.endswith("_" + name):
                return method
        return None

    async def listed():
        _, mcp = build_server(
            "mealie_mcp",
            command_args=["--transport", "stdio", "--auth-type", "none"],
        )
        return {tool.name: tool for tool in await mcp.list_tools()}, mcp

    served, mcp = asyncio.run(listed())
    assert set(served) == set(effects)
    components = registered_tools(mcp)
    for name, effect in sorted(effects.items()):
        annotations = served[name].annotations
        if effect == "write":
            assert annotations.destructive_hint is True, name
            assert annotations.read_only_hint is False, name
            method = owner_method(name)
            served_fn = components[name].fn
            declared = (method is not None and is_declared_destructive(method)) or (
                served_fn is not None and is_declared_destructive(served_fn)
            )
            assert declared is True, name
        else:
            assert annotations.read_only_hint is True, name
            assert annotations.destructive_hint is False, name

    # The two configuration reads serve their closed models: the served
    # output schema is the model's own schema, fixed fields, closed.
    app_schema = served["mealie_check_app_config"].output_schema
    assert app_schema == AppConfigurationStatus.model_json_schema()
    email_schema = served["mealie_check_email_config"].output_schema
    assert email_schema == EmailConfigurationReadiness.model_json_schema()
