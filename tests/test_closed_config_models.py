"""The closed output models of the two configuration reads.

Row CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025: every read tool returning
configuration or credential-capable data has a closed named output model.
The two configuration reads return the fixed-field allowlist models of
``mealie_mcp.config_models``: the Api method picks the allowlist keys from
the upstream response and returns the model, the model is closed, and a
field the upstream adds — even a secret-shaped one minted at run time —
can never reach a tool result. Every HTTP interaction is mocked at the
session boundary; the fake secret-shaped values are minted per test with
``secrets.token_hex(16)`` and are literals nowhere in the tree.
"""

import json
import secrets
from unittest.mock import MagicMock, patch

import pytest
import requests
from pydantic import ValidationError

from mealie_mcp.api_client import Api
from mealie_mcp.config_models import AppConfigurationStatus, EmailConfigurationReadiness

CREDENTIAL_WORDS = ("secret", "token", "password", "key", "credential")

APP_FIELDS = {
    "email_ready",
    "ldap_ready",
    "ldap_disabled",
    "oidc_ready",
    "oidc_disabled",
    "base_url_set",
    "is_up_to_date",
}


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


@pytest.fixture
def server() -> _Server:
    return _Server()


@pytest.fixture
def client(server: _Server) -> Api:
    """The Api with its session boundary mocked; the fixture credential is
    minted at run time, stored nowhere in the tree."""
    api = Api(
        base_url="https://service.example.invalid",
        token=secrets.token_hex(16),
        tls_profile=_profile(),
    )
    with patch.object(api._session, "request", side_effect=server.handle):
        yield api


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025
def test_the_config_reads_return_closed_models_with_exact_fields(client, server):
    """The two configuration reads return their closed models: the exact
    fixed field names, nothing more, and no field named for a credential."""
    server.queue(
        200,
        json.dumps(
            {
                "emailReady": True,
                "ldapReady": False,
                "ldapDisabled": True,
                "oidcReady": True,
                "oidcDisabled": False,
                "baseUrlSet": True,
                "isUpToDate": False,
            }
        ).encode(),
    )
    status = client.check_app_config()
    assert isinstance(status, AppConfigurationStatus)
    assert set(AppConfigurationStatus.model_fields) == APP_FIELDS
    assert status.model_dump() == {
        "email_ready": True,
        "ldap_ready": False,
        "ldap_disabled": True,
        "oidc_ready": True,
        "oidc_disabled": False,
        "base_url_set": True,
        "is_up_to_date": False,
    }

    server.queue(200, json.dumps({"ready": True}).encode())
    readiness = client.check_email_config()
    assert isinstance(readiness, EmailConfigurationReadiness)
    assert set(EmailConfigurationReadiness.model_fields) == {"ready"}
    assert readiness.model_dump() == {"ready": True}

    # No field of either model is named for a credential.
    for model in (AppConfigurationStatus, EmailConfigurationReadiness):
        for field in model.model_fields:
            for word in CREDENTIAL_WORDS:
                assert word not in field, (model.__name__, field)


# spec: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025
def test_a_secret_shaped_extra_field_is_dropped(client, server):
    """A fake upstream payload carries secret-shaped fields the allowlist
    does not name, minted at run time and never stored in the tree: the
    models drop every one of them, and the closed model itself refuses an
    extra field."""
    forged = secrets.token_hex(16)
    server.queue(
        200,
        json.dumps(
            {
                "emailReady": True,
                "ldapReady": True,
                "ldapDisabled": False,
                "oidcReady": True,
                "oidcDisabled": False,
                "baseUrlSet": True,
                "isUpToDate": True,
                "smtpPassword": forged,
                "apiKey": forged,
                "ldapBindPassword": forged,
                "oidcClientSecret": forged,
                "resetToken": forged,
            }
        ).encode(),
    )
    status = client.check_app_config()
    dumped = status.model_dump()
    assert set(dumped) == APP_FIELDS
    assert forged not in dumped.values()
    assert not any(hasattr(status, name) for name in dumped if name not in APP_FIELDS)

    server.queue(
        200,
        json.dumps({"ready": True, "mailPassword": forged, "smtpSecret": forged}).encode(),
    )
    readiness = client.check_email_config()
    assert readiness.model_dump() == {"ready": True}

    # The closed model itself refuses a field outside its allowlist.
    base = {
        "email_ready": True,
        "ldap_ready": True,
        "ldap_disabled": True,
        "oidc_ready": True,
        "oidc_disabled": True,
        "base_url_set": True,
        "is_up_to_date": True,
    }
    with pytest.raises(ValidationError):
        AppConfigurationStatus(**base, **{"smtp_password": forged})
