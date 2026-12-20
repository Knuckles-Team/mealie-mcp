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


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024
def test_the_served_lifecycle_tools_carry_their_declared_effects():
    """The effect table of every lifecycle tool this lane serves, checked on
    the real served surface built offline: each write is gated destructive
    by its explicit declaration, never by the SDK's name or verb tokens,
    and the read stays a read. The table is keyed by served name, so a
    lifecycle tool that loses its declaration fails here."""
    from scion_sdk.connector import build_server
    from scion_sdk.mcp.destructive import is_declared_destructive

    effects = {
        "mealie_find_user": "read",
        "mealie_ensure_user": "write",
        "mealie_remove_user": "write",
        "mealie_generate_token": "write",
        "mealie_create_invite_token": "write",
    }
    methods = {
        "mealie_find_user": Api.find_user,
        "mealie_ensure_user": Api.ensure_user,
        "mealie_remove_user": Api.remove_user,
        "mealie_generate_token": Api.generate_token,
        "mealie_create_invite_token": Api.create_invite_token,
    }

    async def listed():
        _, mcp = build_server(
            "mealie_mcp",
            command_args=["--transport", "stdio", "--auth-type", "none"],
        )
        return {tool.name: tool for tool in await mcp.list_tools()}

    served = asyncio.run(listed())
    for name, effect in sorted(effects.items()):
        assert name in served
        annotations = served[name].annotations
        if effect == "write":
            assert annotations.destructive_hint is True
            assert annotations.read_only_hint is False
            assert is_declared_destructive(methods[name]) is True
        else:
            assert annotations.read_only_hint is True
            assert annotations.destructive_hint is False
