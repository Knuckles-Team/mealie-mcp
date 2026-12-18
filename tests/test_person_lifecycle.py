"""The person's account lifecycle on the Mealie server.

Rows R021-R024 of the connector-content family: exact find, an ensure in a
named group and household with no exposed password, sensitive reset and
invitation tokens, and removal as the only way to end access. Every HTTP
interaction is mocked at the session boundary; no test reaches a live
service and no fixture carries a real credential.
"""

import json
import logging
from unittest.mock import MagicMock, patch

import pytest
import requests
from fastmcp import Client, FastMCP
from scion_sdk.exceptions import RefusalError
from scion_sdk.mcp.method_tools import register_method_tools

from mealie_mcp.api_client import Api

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
def client(server: _Server) -> Api:
    api = Api(
        base_url="https://service.example.invalid",
        token="test-token",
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
