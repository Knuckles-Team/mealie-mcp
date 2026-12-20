#!/usr/bin/env python
# ============================================================================
# Hand-written person-lifecycle composites. These are NOT generated
# operations: the generated calls of this class stay untouched, except the
# two token calls the lifecycle row names — generate_token carries the R023
# issuance audit — and each composite below composes them into one served
# tool (spec rows CONN-MEALIE-MCP-CONNECTOR-CONTENT-R021 to R024).
# ============================================================================
import secrets
import uuid
from collections.abc import Mapping
from typing import Any

from scion_sdk.exceptions import RefusalError
from scion_sdk.mcp.destructive import destructive_operation

from mealie_mcp.api.api_client_base import BaseApiClient
from mealie_mcp.config_models import AppConfigurationStatus, EmailConfigurationReadiness
from mealie_mcp.person_models import UserAccount, UserEnsured, UserFound, UserRemoved
from mealie_mcp.person_tools import record_token_issuance

#: The authentication methods ``mealie_ensure_user`` accepts, mapped to the
#: upstream auth-method values: ``oidc`` is the identity-provider sign-in and
#: ``local`` is the service's own password sign-in.
_AUTH_METHODS: dict[str, str] = {"oidc": "OIDC", "local": "Mealie"}

#: The user record field each lookup argument matches against.
_LOOKUP_FIELDS: dict[str, str] = {"email": "email", "username": "username"}


def _safe_lookup_value(name: str, value: str) -> str:
    """A stripped lookup value the upstream query filter grammar can carry."""
    text = str(value or "").strip()
    if not text:
        raise RefusalError("INVALID_INPUT", f"{name} must not be empty")
    if any(character in text for character in ('"', "\\", "\n", "\r")):
        raise RefusalError(
            "INVALID_INPUT",
            f"{name} must not carry quotes, backslashes or line breaks",
        )
    return text


def _record_matches(record: Mapping[str, Any], field: str, value: str) -> bool:
    """True when the record's ``field`` equals ``value`` under the lookup rule.

    Mealie lower-cases every e-mail on write, so the e-mail comparison folds
    case; the user name compares exactly.
    """
    got = record.get(field)
    if got is None:
        return False
    text = str(got)
    if field == "email":
        return text.strip().casefold() == value.casefold()
    return text == value


def _user_account(record: Mapping[str, Any]) -> UserAccount:
    """Condense one user record to the lifecycle answer; no secret field is read."""
    user_id = record.get("id")
    username = record.get("username")
    full_name = record.get("fullName")
    group = record.get("group")
    household = record.get("household")
    auth_method = record.get("authMethod")
    return UserAccount(
        id=str(user_id) if user_id else None,
        username=str(username) if username else None,
        full_name=str(full_name) if full_name else None,
        group=str(group) if group else None,
        household=str(household) if household else None,
        is_administrator=bool(record.get("admin")),
        auth_method=str(auth_method) if auth_method else None,
    )


def _app_configuration_status(record: Any) -> AppConfigurationStatus:
    """Condense the upstream check answer to its seven fixed booleans.

    Mealie serialises its models camel-cased; the pick reads the allowlist
    only, so no field the upstream adds — not even a secret-shaped one —
    reaches the model. Every value is coerced to a boolean.
    """
    record = record if isinstance(record, Mapping) else {}
    return AppConfigurationStatus(
        email_ready=bool(record.get("emailReady")),
        ldap_ready=bool(record.get("ldapReady")),
        ldap_disabled=bool(record.get("ldapDisabled")),
        oidc_ready=bool(record.get("oidcReady")),
        oidc_disabled=bool(record.get("oidcDisabled")),
        base_url_set=bool(record.get("baseUrlSet")),
        is_up_to_date=bool(record.get("isUpToDate")),
    )


def _named_records(page: Any) -> list[str]:
    """The canonical names of one admin list page, matched by name or slug."""
    items = page.get("items") if isinstance(page, dict) else None
    names = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        slug = str(item.get("slug") or "").strip()
        if name or slug:
            names.append(name or slug)
    return names


def _resolve_name(names: list[str], wanted: str, refusal: str, plural: str) -> str:
    """The canonical name of ``wanted`` among ``names``, or a typed refusal."""
    want = str(wanted).strip().casefold()
    for name in names:
        if name.casefold() == want:
            return name
    raise RefusalError(
        refusal,
        f"the {plural[:-1]} '{wanted}' does not exist; the ensure tool never "
        f"creates {plural}",
    )


class Api(BaseApiClient):
    def get_app_info(self, accept_language: Any | None = None) -> Any:
        """Get App Info"""
        params = None
        return self.request("GET", "/api/admin/about", params=params, data=None)

    def get_app_statistics(self, accept_language: Any | None = None) -> Any:
        """Get App Statistics"""
        params = None
        return self.request(
            "GET", "/api/admin/about/statistics", params=params, data=None
        )

    def check_app_config(
        self, accept_language: Any | None = None
    ) -> AppConfigurationStatus:
        """Check App Config"""
        params = None
        raw = self.request("GET", "/api/admin/about/check", params=params, data=None)
        # Row: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025 — the upstream check
        # answer is seven fixed booleans; the allowlist pick is the model's
        # whole content, so a field the upstream adds cannot reach the
        # result and the read stays a read.
        return _app_configuration_status(raw)

    def get_admin_users(
        self,
        order_by: Any | None = None,
        order_by_null_position: Any | None = None,
        order_direction: Any | None = None,
        query_filter: Any | None = None,
        pagination_seed: Any | None = None,
        page: int | None = None,
        per_page: int | None = None,
        accept_language: Any | None = None,
    ) -> Any:
        """Get All"""
        params: dict[str, Any] = {}
        if order_by is not None:
            params["orderBy"] = order_by
        if order_by_null_position is not None:
            params["orderByNullPosition"] = order_by_null_position
        if order_direction is not None:
            params["orderDirection"] = order_direction
        if query_filter is not None:
            params["queryFilter"] = query_filter
        if pagination_seed is not None:
            params["paginationSeed"] = pagination_seed
        if page is not None:
            params["page"] = page
        if per_page is not None:
            params["perPage"] = per_page
        return self.request("GET", "/api/admin/users", params=params, data=None)

    def post_admin_users(self, data: dict, accept_language: Any | None = None) -> Any:
        """Create One"""
        params = None
        return self.request("POST", "/api/admin/users", params=params, data=data)

    def unlock_users(
        self, force: bool | None = None, accept_language: Any | None = None
    ) -> Any:
        """Unlock Users"""
        params: dict[str, Any] = {}
        if force is not None:
            params["force"] = force
        return self.request("POST", "/api/admin/users/unlock", params=params, data=None)

    def get_admin_users_item_id(
        self, item_id: str, accept_language: Any | None = None
    ) -> Any:
        """Get One"""
        params = None
        return self.request(
            "GET", f"/api/admin/users/{item_id}", params=params, data=None
        )

    def put_admin_users_item_id(
        self, item_id: str, data: dict, accept_language: Any | None = None
    ) -> Any:
        """Update One"""
        params = None
        return self.request(
            "PUT", f"/api/admin/users/{item_id}", params=params, data=data
        )

    # Row: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R023 — the minted reset token
    # grants a sign-in, so this write carries the explicit destructive
    # declaration: the owner-approval gate until scion-sdk 0.18.1 replaces
    # destructive_operation with approval_required; the served ``confirm``
    # argument is only the second layer of that gate, never its source.
    @destructive_operation
    def generate_token(self, data: dict, accept_language: Any | None = None) -> Any:
        """Generate Token"""
        params = None
        result = self.request(
            "POST", "/api/admin/users/password-reset-token", params=params, data=data
        )
        # Row R023: the reset token is a sensitive result; the issuance
        # audit holds its length and digest only, never the value.
        record_token_issuance(result, purpose="password-reset")
        return result

    def delete_admin_users_item_id(
        self, item_id: str, accept_language: Any | None = None
    ) -> Any:
        """Delete One"""
        params = None
        return self.request(
            "DELETE", f"/api/admin/users/{item_id}", params=params, data=None
        )

    def get_admin_households(
        self,
        order_by: Any | None = None,
        order_by_null_position: Any | None = None,
        order_direction: Any | None = None,
        query_filter: Any | None = None,
        pagination_seed: Any | None = None,
        page: int | None = None,
        per_page: int | None = None,
        accept_language: Any | None = None,
    ) -> Any:
        """Get All"""
        params: dict[str, Any] = {}
        if order_by is not None:
            params["orderBy"] = order_by
        if order_by_null_position is not None:
            params["orderByNullPosition"] = order_by_null_position
        if order_direction is not None:
            params["orderDirection"] = order_direction
        if query_filter is not None:
            params["queryFilter"] = query_filter
        if pagination_seed is not None:
            params["paginationSeed"] = pagination_seed
        if page is not None:
            params["page"] = page
        if per_page is not None:
            params["perPage"] = per_page
        return self.request("GET", "/api/admin/households", params=params, data=None)

    def post_admin_households(
        self, data: dict, accept_language: Any | None = None
    ) -> Any:
        """Create One"""
        params = None
        return self.request("POST", "/api/admin/households", params=params, data=data)

    def get_admin_households_item_id(
        self, item_id: str, accept_language: Any | None = None
    ) -> Any:
        """Get One"""
        params = None
        return self.request(
            "GET", f"/api/admin/households/{item_id}", params=params, data=None
        )

    def put_admin_households_item_id(
        self, item_id: str, data: dict, accept_language: Any | None = None
    ) -> Any:
        """Update One"""
        params = None
        return self.request(
            "PUT", f"/api/admin/households/{item_id}", params=params, data=data
        )

    def delete_admin_households_item_id(
        self, item_id: str, accept_language: Any | None = None
    ) -> Any:
        """Delete One"""
        params = None
        return self.request(
            "DELETE", f"/api/admin/households/{item_id}", params=params, data=None
        )

    def get_admin_groups(
        self,
        order_by: Any | None = None,
        order_by_null_position: Any | None = None,
        order_direction: Any | None = None,
        query_filter: Any | None = None,
        pagination_seed: Any | None = None,
        page: int | None = None,
        per_page: int | None = None,
        accept_language: Any | None = None,
    ) -> Any:
        """Get All"""
        params: dict[str, Any] = {}
        if order_by is not None:
            params["orderBy"] = order_by
        if order_by_null_position is not None:
            params["orderByNullPosition"] = order_by_null_position
        if order_direction is not None:
            params["orderDirection"] = order_direction
        if query_filter is not None:
            params["queryFilter"] = query_filter
        if pagination_seed is not None:
            params["paginationSeed"] = pagination_seed
        if page is not None:
            params["page"] = page
        if per_page is not None:
            params["perPage"] = per_page
        return self.request("GET", "/api/admin/groups", params=params, data=None)

    def post_admin_groups(self, data: dict, accept_language: Any | None = None) -> Any:
        """Create One"""
        params = None
        return self.request("POST", "/api/admin/groups", params=params, data=data)

    def get_admin_groups_item_id(
        self, item_id: str, accept_language: Any | None = None
    ) -> Any:
        """Get One"""
        params = None
        return self.request(
            "GET", f"/api/admin/groups/{item_id}", params=params, data=None
        )

    def put_admin_groups_item_id(
        self, item_id: str, data: dict, accept_language: Any | None = None
    ) -> Any:
        """Update One"""
        params = None
        return self.request(
            "PUT", f"/api/admin/groups/{item_id}", params=params, data=data
        )

    def delete_admin_groups_item_id(
        self, item_id: str, accept_language: Any | None = None
    ) -> Any:
        """Delete One"""
        params = None
        return self.request(
            "DELETE", f"/api/admin/groups/{item_id}", params=params, data=None
        )

    def check_email_config(
        self, accept_language: Any | None = None
    ) -> EmailConfigurationReadiness:
        """Check Email Config"""
        params = None
        raw = self.request("GET", "/api/admin/email", params=params, data=None)
        # Row: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025 — upstream answers one
        # boolean (EmailReady); the payload cannot hold a mail credential, so
        # the read stays a read behind its closed model.
        record = raw if isinstance(raw, Mapping) else {}
        return EmailConfigurationReadiness(ready=bool(record.get("ready")))

    def send_test_email(self, data: dict, accept_language: Any | None = None) -> Any:
        """Send Test Email"""
        params = None
        return self.request("POST", "/api/admin/email", params=params, data=data)

    def get_admin_backups(self, accept_language: Any | None = None) -> Any:
        """Get All"""
        params = None
        return self.request("GET", "/api/admin/backups", params=params, data=None)

    def post_admin_backups(self, accept_language: Any | None = None) -> Any:
        """Create One"""
        params = None
        return self.request("POST", "/api/admin/backups", params=params, data=None)

    def get_admin_backups_file_name(
        self, file_name: str, accept_language: Any | None = None
    ) -> Any:
        """Get One"""
        params = None
        return self.request(
            "GET", f"/api/admin/backups/{file_name}", params=params, data=None
        )

    def delete_admin_backups_file_name(
        self, file_name: str, accept_language: Any | None = None
    ) -> Any:
        """Delete One"""
        params = None
        return self.request(
            "DELETE", f"/api/admin/backups/{file_name}", params=params, data=None
        )

    def upload_one(self, data: dict, accept_language: Any | None = None) -> Any:
        """Upload One"""
        params = None
        return self.request(
            "POST", "/api/admin/backups/upload", params=params, data=data
        )

    def import_one(self, file_name: str, accept_language: Any | None = None) -> Any:
        """Import One"""
        params = None
        return self.request(
            "POST", f"/api/admin/backups/{file_name}/restore", params=params, data=None
        )

    def get_maintenance_summary(self, accept_language: Any | None = None) -> Any:
        """Get Maintenance Summary"""
        params = None
        return self.request("GET", "/api/admin/maintenance", params=params, data=None)

    def get_storage_details(self, accept_language: Any | None = None) -> Any:
        """Get Storage Details"""
        params = None
        return self.request(
            "GET", "/api/admin/maintenance/storage", params=params, data=None
        )

    def clean_images(self, accept_language: Any | None = None) -> Any:
        """Clean Images"""
        params = None
        return self.request(
            "POST", "/api/admin/maintenance/clean/images", params=params, data=None
        )

    def clean_temp(self, accept_language: Any | None = None) -> Any:
        """Clean Temp"""
        params = None
        return self.request(
            "POST", "/api/admin/maintenance/clean/temp", params=params, data=None
        )

    def clean_recipe_folders(self, accept_language: Any | None = None) -> Any:
        """Clean Recipe Folders"""
        params = None
        return self.request(
            "POST",
            "/api/admin/maintenance/clean/recipe-folders",
            params=params,
            data=None,
        )

    def debug_openai(
        self, accept_language: Any | None = None, data: dict | None = None
    ) -> Any:
        """Debug Openai"""
        params = None
        return self.request("POST", "/api/admin/debug/openai", params=params, data=data)

    # -- hand-written person-lifecycle composites (rows R021-R024) --

    def _admin_users_matching(self, field: str, value: str) -> list[dict]:
        """The users whose ``field`` equals ``value``, from one page of the admin list.

        The admin user list is queried with the upstream's own exact
        ``queryFilter`` and the returned page is re-checked here; more than
        one match refuses with USER_LOOKUP_AMBIGUOUS.
        """
        page = self.get_admin_users(query_filter=f'{field} = "{value}"')
        items = page.get("items") if isinstance(page, dict) else None
        matches = [
            item
            for item in items or []
            if isinstance(item, dict) and _record_matches(item, field, value)
        ]
        if len(matches) > 1:
            raise RefusalError(
                "USER_LOOKUP_AMBIGUOUS",
                f"{len(matches)} users match the value; the lookup needs a unique one",
            )
        return matches

    def find_user(
        self, *, email: str | None = None, username: str | None = None
    ) -> UserFound:
        """Find one user by e-mail or user name.

        Takes exactly one of ``email`` or ``username``, queries the admin
        user list with an exact filter, and returns at most one user: id,
        user name, full name, group and household as names, whether the user
        is an administrator, and the authentication method. It returns no
        password hash or token. No match answers ``found: false``.
        """
        given = {
            name: value
            for name, value in (("email", email), ("username", username))
            if value is not None and str(value).strip()
        }
        if len(given) != 1:
            raise RefusalError(
                "INVALID_INPUT",
                "the lookup takes exactly one of email or username",
            )
        name, value = next(iter(given.items()))
        value = _safe_lookup_value(name, value)
        if name == "email":
            # Mealie stores every e-mail lower-cased, so the exact filter
            # carries the folded form.
            value = value.casefold()
        matches = self._admin_users_matching(_LOOKUP_FIELDS[name], value)
        if not matches:
            return UserFound(found=False)
        return UserFound(found=True, user=_user_account(matches[0]))

    # Row: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R022 — the declared effect
    # (destructive, the row's access_grant gated by approval) is the
    # owner-approval gate until scion-sdk 0.18.1 replaces
    # destructive_operation with approval_required; the served ``confirm``
    # argument is only the second layer of that gate, never its source.
    @destructive_operation
    def ensure_user(
        self,
        *,
        username: str,
        email: str,
        full_name: str,
        group: str,
        household: str,
        auth_method: str = "oidc",
    ) -> UserEnsured:
        """Ensure a user exists in a named group and household.

        A user found by e-mail in the group and household reports
        ``unchanged``. Otherwise it creates the user with the given
        authentication method (``oidc`` or ``local``), no administrator flag
        and every advanced permission off, and a random password that the
        connector generates, never returns, never logs and discards; the only
        ways in are the identity provider the user is attached to by e-mail,
        or a reset link from ``mealie_generate_token``. A group or household
        that does not exist is refused, never created.
        """
        if auth_method not in _AUTH_METHODS:
            raise RefusalError(
                "INVALID_INPUT",
                "the auth method is oidc or local; an unknown method is "
                "refused before any request",
            )
        for name, value in (
            ("username", username),
            ("email", email),
            ("full_name", full_name),
            ("group", group),
            ("household", household),
        ):
            if not str(value or "").strip():
                raise RefusalError("INVALID_INPUT", f"{name} must not be empty")
        email_key = str(email).strip().casefold()
        matches = self._admin_users_matching("email", email_key)
        if matches:
            found = matches[0]
            if bool(found.get("admin")):
                raise RefusalError(
                    "ADMIN_NOT_ALLOWED",
                    "the user found by e-mail is an administrator; the ensure "
                    "tool never manages an administrator",
                )
            if (
                str(found.get("group") or "").strip().casefold()
                == str(group).strip().casefold()
                and str(found.get("household") or "").strip().casefold()
                == str(household).strip().casefold()
            ):
                return UserEnsured(status="unchanged", user=_user_account(found))
            raise RefusalError(
                "INVALID_INPUT",
                "the e-mail is already attached to a user in another group or "
                "household; the tool moves no user and creates no duplicate",
            )
        groups = _named_records(self.get_admin_groups())
        group_name = _resolve_name(groups, group, "GROUP_NOT_FOUND", "groups")
        households = _named_records(self.get_admin_households())
        household_name = _resolve_name(
            households, household, "HOUSEHOLD_NOT_FOUND", "households"
        )
        # The generated password lives in this frame and the request body
        # only; it is never an argument, a result, a log line or an audit
        # record, and the frame discards it when the call returns.
        password = secrets.token_urlsafe(32)
        body = {
            "username": username,
            "email": email,
            "fullName": full_name,
            "password": password,
            "authMethod": _AUTH_METHODS[auth_method],
            "admin": False,
            "advanced": False,
            "canInvite": False,
            "canManage": False,
            "canManageHousehold": False,
            "canOrganize": False,
            "group": group_name,
            "household": household_name,
        }
        try:
            created = self.post_admin_users(data=body)
        except Exception as exc:
            if "API error: 409" not in str(exc):
                raise
            # The create lost a race to the same e-mail: re-read and report.
            raced = self._admin_users_matching("email", email_key)
            if not raced:
                raise
            return UserEnsured(status="unchanged", user=_user_account(raced[0]))
        user = (
            _user_account(created)
            if isinstance(created, dict)
            else UserAccount(
                username=username,
                full_name=full_name,
                group=group_name,
                household=household_name,
                is_administrator=False,
                auth_method=_AUTH_METHODS[auth_method],
            )
        )
        return UserEnsured(status="created", user=user)

    # Row: CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024 — the declared effect
    # (destructive) is the owner-approval gate until scion-sdk 0.18.1
    # replaces destructive_operation with approval_required; the served
    # ``confirm`` argument is only the second layer of that gate, never
    # its source.
    @destructive_operation
    def remove_user(self, *, user_id: str) -> UserRemoved:
        """Remove a user, the only change that ends a person's access.

        The upstream has no disabled state for a user, so removing the
        account is the only way to end access. The tool refuses an
        administrator and the caller's own account, reports the household
        the user belonged to, and removes the account. Recipes, meal plans
        and lists belong to the household, so they stay; the user's own
        favourites and ratings go. A removed user reports ``unchanged`` on
        a repeat. The served ``confirm`` argument is the second layer of
        the owner-approval gate declared above, never its source.
        """
        wanted = str(user_id or "").strip()
        if not wanted:
            raise RefusalError("INVALID_INPUT", "user_id must not be empty")
        try:
            uuid.UUID(wanted)
        except ValueError:
            # Mealie names a user by a UUID; an id that is not one names no
            # user, and checking here keeps a malformed id from being
            # reported as an unchanged account by the idempotent path below.
            raise RefusalError(
                "USER_NOT_FOUND", f"the user '{wanted}' does not exist"
            ) from None
        try:
            record = self.get_admin_users_item_id(item_id=wanted)
        except Exception as exc:
            if "API error: 404" not in str(exc):
                raise
            # The account no longer exists: a repeat removal and a removal
            # raced by another caller both land here and report unchanged.
            return UserRemoved(status="unchanged", user_id=wanted)
        if not isinstance(record, dict):
            raise RefusalError("USER_NOT_FOUND", f"the user '{wanted}' does not exist")
        caller = self.get_logged_in_user()
        caller_id = str(caller.get("id") or "") if isinstance(caller, dict) else ""
        if caller_id and caller_id == wanted:
            raise RefusalError(
                "ADMIN_REMOVAL_REFUSED",
                "the caller cannot remove their own account",
            )
        if bool(record.get("admin")):
            raise RefusalError(
                "ADMIN_REMOVAL_REFUSED",
                "removing an administrator is refused; demotion or the "
                "identity-provider membership ends an administrator first",
            )
        household = record.get("household")
        username = record.get("username")
        try:
            self.delete_admin_users_item_id(item_id=wanted)
        except Exception as exc:
            if "API error: 404" not in str(exc):
                raise
            # The removal raced another caller that removed it first.
            return UserRemoved(status="unchanged", user_id=wanted)
        return UserRemoved(
            status="removed",
            user_id=wanted,
            username=str(username) if username else None,
            household=str(household) if household else None,
        )
