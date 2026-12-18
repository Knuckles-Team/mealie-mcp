#!/usr/bin/env python
# ============================================================================
# Hand-written person-lifecycle composites. These are NOT generated
# operations: the generated calls of this class stay untouched, and each
# composite below composes them into one served tool (spec rows
# CONN-MEALIE-MCP-CONNECTOR-CONTENT-R021 to R024).
# ============================================================================
from collections.abc import Mapping
from typing import Any

from scion_sdk.exceptions import RefusalError

from mealie_mcp.api.api_client_base import BaseApiClient
from mealie_mcp.person_models import UserAccount, UserFound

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

    def check_app_config(self, accept_language: Any | None = None) -> Any:
        """Check App Config"""
        params = None
        return self.request("GET", "/api/admin/about/check", params=params, data=None)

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

    def generate_token(self, data: dict, accept_language: Any | None = None) -> Any:
        """Generate Token"""
        params = None
        return self.request(
            "POST", "/api/admin/users/password-reset-token", params=params, data=data
        )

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

    def check_email_config(self, accept_language: Any | None = None) -> Any:
        """Check Email Config"""
        params = None
        return self.request("GET", "/api/admin/email", params=params, data=None)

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
