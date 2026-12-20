# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.3.8] - 2026-12-03

### Changed
- Require scion-sdk 0.14.1. The server starts under the SDK's served-security profile and its owner-approval check.

## [2.3.6] - 2026-10-30

### Changed
- Require `scion-sdk>=0.6.4,<0.7.0`; migrate imports to `scion_sdk`.

## [2.3.5] - 2026-10-26

### Added
- Canonical spec-delivery Pages publication and a packaged connector development skill.

## [2.3.4] - 2026-10-24

### Changed
- Central connector migration: requires `agent-connector-sdk>=0.5.4`; server bootstrap, version, containers, ontology artifacts, security scaffold and pre-commit config are provided centrally.

## [Unreleased]

### Added
- Action-Routed dynamic metaprogramming to drastically reduce tool limits while preserving 1:1 endpoint parity
- Closed output models for the configuration reads: `mealie_check_app_config` and `mealie_check_email_config` return the fixed-field allowlist models `AppConfigurationStatus` and `EmailConfigurationReadiness`, and the served surface carries their closed schemas, so a field the upstream adds cannot reach a result.
- Person account lifecycle: `mealie_find_user` finds one user by e-mail or user name with the group and household names, and returns no password hash or token.
- Person account lifecycle: `mealie_ensure_user` creates a user in a named group and household with no administrator flag, every advanced permission off and a generated password that is never returned, logged or stored; a repeat reports unchanged and sends no write.
- Person account lifecycle: `mealie_generate_token` and `mealie_create_invite_token` mark their token result sensitive, so it reaches only the caller and is recorded as its length and digest only; the connector audits each issuance by length and a short digest, never the value.
- Person account lifecycle: `mealie_remove_user` removes a user, the only change that ends a person's access; it refuses an administrator and the caller's own account, reports the household the user belonged to, leaves the household's recipes, meal plans and lists behind, and a removed user reports unchanged on a repeat.

### Changed
- Replaced 246 independent tools with 10 tag-grouped dynamic routers
- Standardized tool schemas and removed any underscored parameters
- Declared the destructive effect explicitly on every person-lifecycle write — `mealie_ensure_user`, `mealie_remove_user`, `mealie_generate_token` and `mealie_create_invite_token` — so each is gated by the owner approval until scion-sdk 0.18.1; the served `confirm` argument is only the second layer of that gate.
- Declared the effect of every served tool: the one mechanism in `mealie_mcp/tool_effects.py` applies the SDK destructive declaration at package import to every write-verb Api method and to the value-bearing tools (the OAuth pair, the token refresh, the invitation-token list and the export download token); the served annotation follows the declaration, never the tool name, and the whole served surface matches the effect enumeration table of `tests/test_person_lifecycle.py`.

### Fixed
- Pydantic V2 validations and Pytest failures related to missing parameters or schema conflicts

## [0.2.55] - 2026-04-29

### Added
- Initial release
