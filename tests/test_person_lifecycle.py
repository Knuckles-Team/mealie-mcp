"""The person's account lifecycle on the Mealie server.

Rows R021-R024 of the connector-content family: exact find, an ensure in a
named group and household with no exposed password, sensitive reset and
invitation tokens, and removal as the only way to end access. Every HTTP
interaction is mocked at the session boundary; no test reaches a live
service and no fixture carries a real credential.
"""

import json
from unittest.mock import MagicMock, patch

import pytest
import requests
from scion_sdk.exceptions import RefusalError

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
