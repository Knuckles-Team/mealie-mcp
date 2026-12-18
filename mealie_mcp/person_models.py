#!/usr/bin/python
"""Pydantic response models for the person account-lifecycle tools.

The lifecycle models derive from :class:`SecretSafeModel`, whose validator
drops every credential-named field from the input mapping, so a password hash
or a sign-in token never reaches a tool result (spec rows
CONN-MEALIE-MCP-CONNECTOR-CONTENT-R021 to R024).
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

_SECRET_NAMES = frozenset(
    {
        "token",
        "secret",
        "password",
        "passwd",
        "pwhash",
        "password_hash",
        "authorization",
        "private_key",
        "secret_key",
        "api_key",
        "apikey",
        "access_key",
    }
)
_SECRET_SUFFIXES = (
    "_token",
    "_secret",
    "_password",
    "_passwd",
    "_private_key",
    "_secret_key",
    "_api_key",
    "_access_key",
)


def is_secret_field(name: object) -> bool:
    """True when a field name holds a credential (token, secret, password, key)."""
    lowered = str(name).strip().lower()
    return lowered in _SECRET_NAMES or lowered.endswith(_SECRET_SUFFIXES)


class SecretSafeModel(BaseModel):
    """Base of the account-lifecycle response models.

    A credential field never reaches a tool result: this validator drops
    every secret-named key from the input mapping before the model is built.
    """

    model_config = ConfigDict(extra="allow")

    @model_validator(mode="before")
    @classmethod
    def _drop_secret_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        return {key: value for key, value in data.items() if not is_secret_field(key)}


class UserAccount(SecretSafeModel):
    """One user as the account-lifecycle tools return it.

    It carries the id, the user name, the full name, the group and household
    as names, whether the user is an administrator and the authentication
    method — and nothing else: no password hash and no sign-in token.
    """

    id: str | None = Field(default=None, description="The user id.")
    username: str | None = Field(default=None, description="The user name.")
    full_name: str | None = Field(default=None, description="The full name.")
    group: str | None = Field(default=None, description="The group name.")
    household: str | None = Field(default=None, description="The household name.")
    is_administrator: bool = Field(
        default=False, description="Whether the user is an administrator."
    )
    auth_method: str | None = Field(
        default=None, description="The upstream authentication method."
    )


class UserFound(SecretSafeModel):
    """The answer of one exact user lookup: at most one user, or found false."""

    found: bool = Field(default=False, description="Whether a user matched.")
    user: UserAccount | None = Field(default=None, description="The matched user.")


class UserEnsured(SecretSafeModel):
    """The answer of one ensure-user call.

    ``status`` is ``created`` when the call created the user and ``unchanged``
    when the user already existed in the named group and household.
    """

    status: str = Field(default="", description="created or unchanged.")
    user: UserAccount | None = Field(default=None, description="The user.")


class UserRemoved(SecretSafeModel):
    """The answer of one remove-user call.

    ``status`` is ``removed`` when the call removed the account and
    ``unchanged`` when the account no longer existed. ``household`` names the
    household the user belonged to; the household's recipes, meal plans and
    lists stay behind.
    """

    status: str = Field(default="", description="removed or unchanged.")
    user_id: str | None = Field(default=None, description="The removed user id.")
    username: str | None = Field(default=None, description="The removed user name.")
    household: str | None = Field(
        default=None, description="The household the user belonged to."
    )
