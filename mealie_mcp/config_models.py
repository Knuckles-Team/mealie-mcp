#!/usr/bin/python
"""Closed output models for the connector's configuration reads.

Spec row CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025: every read tool returning
configuration or credential-capable data has a closed named output model.
These two models are the whole answer of ``mealie_check_app_config`` and
``mealie_check_email_config``: fixed fields picked from an allowlist of the
upstream response, closed with ``extra="forbid"``, so a field the upstream
adds — even a secret-shaped one — can never reach a tool result. The models
derive from ``pydantic.BaseModel`` directly and never from the lifecycle's
secret-safe base, whose open ``extra`` would advertise the openness this row
forbids.
"""

from pydantic import BaseModel, ConfigDict, Field


class ClosedConfigurationModel(BaseModel):
    """Base of the configuration-read models: fixed fields only, closed."""

    model_config = ConfigDict(extra="forbid")


class AppConfigurationStatus(ClosedConfigurationModel):
    """The seven readiness booleans of ``GET /api/admin/about/check``.

    Upstream answers with a fixed ``CheckAppConfig`` shape. These fields are
    the tool's whole function: which integrations are ready, whether the
    service's base URL is set and whether the install is up to date. Every
    field is a readiness boolean; no field carries a credential.
    """

    email_ready: bool = Field(description="Whether the mail transport is configured.")
    ldap_ready: bool = Field(description="Whether LDAP is available to log in with.")
    ldap_disabled: bool = Field(description="Whether LDAP login is switched off.")
    oidc_ready: bool = Field(description="Whether the identity provider is configured.")
    oidc_disabled: bool = Field(
        description="Whether identity-provider login is switched off."
    )
    base_url_set: bool = Field(
        description="Whether the service's base URL is set beyond its default."
    )
    is_up_to_date: bool = Field(
        description="Whether the install runs the latest release."
    )


class EmailConfigurationReadiness(ClosedConfigurationModel):
    """The single readiness boolean of ``GET /api/admin/email``.

    Upstream answers with a fixed ``EmailReady`` shape: one boolean saying
    whether the mail transport is configured. The upstream payload cannot
    hold a mail credential, so the read stays a read behind this closed
    model.
    """

    ready: bool = Field(description="Whether the mail transport is configured.")
