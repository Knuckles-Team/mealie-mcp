# CONN-MEALIE-MCP-CONNECTOR-CONTENT — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001` | `tests/test_default_content_surfaces.py::test_default_content_surfaces` (planned) | `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. |
| T-002 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002` | `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` | The served Turtle declares none of the listed core terms. |

## Negative and boundary cases

Each proving test above includes the refusal or error case that its row names. A vendor outage or an unauthorised call must return the SDK typed error.

## Quality and release proof

Run `uv run pytest tests` and `pre-commit run --all-files` from the repository root. A planned test is added by the code change that lands the row.

## Row test entries

- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R003`: `tests/test_scion_0_17.py::test_the_scion_sdk_0_17_line_is_served` — parses pyproject.toml, asserts every scion-sdk requirement holds >=0.17.1,<0.18, reads uv.lock for a resolved 0.17.x scion-sdk, and imports the SDK RefusalError the served refusals ride on.
- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004`: `tests/test_surface_aggregator.py::test_the_served_surface_is_byte_identical` (planned): the served surface reads byte-identical through the declaration module alone and through the aggregator's reachable modules.
- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005`: `tests/test_link_emission.py::test_the_recipe_class_is_a_peer_of_the_contract`, `tests/test_link_emission.py::test_nutrition_block_keys_become_nutrient_names`, `tests/test_link_emission.py::test_a_recipe_carries_one_normalized_key_per_stated_nutrient`, `tests/test_link_emission.py::test_the_ingest_shares_one_node_and_counts_refusals` (the emitted record carries the edge with the contract and role, the key normalizes through the contract, and a record with an unusable key yields a counted per-edge refusal that does not fail the run), `tests/test_served_declaration.py::test_the_served_declaration_carries_the_declared_edges`
- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006`: none yet (planned): the bound tests are named when the row is implemented.
- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007`: `tests/test_connector_declaration.py::test_the_profile_covers_every_served_tool_exactly_once`, `tests/test_connector_declaration.py::test_the_declaration_names_only_what_the_connector_serves`
- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R008`: `tests/test_tool_effects.py::test_every_served_tool_states_read_only_destructive_or_an_effect`

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R003` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R003` (the bound test fails when a pin leaves the 0.17 line or the lock resolves another line) |
| `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004` | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004` (a malformed aggregator re-export refuses at the reader, naming the module and the line). | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004` (the reader follows the aggregator's in-package imports; without the reachable modules it reads nothing rather than a partial surface). | n/a: the audit reads the package offline and holds no shared state. | n/a: the audit reads every reachable module in one run and reports all gaps at once. | n/a: the read is deterministic over the package content. | n/a: the read sets no limit and walks the package only. | n/a: the audit reads the package and holds no credentials. | n/a: the re-export is a module shape inside the package; a rollback restores the single-module declaration file. |
| `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005` | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005` (a value that is no usable key refuses that one edge with LINK_KEY_INVALID; the run completes) | n/a: the key function ships in the pinned scion-sdk | n/a: the key is a pure function of the record's field | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005` (a refused key leaves the record and its other edges in the batch) | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005` (the key node id is a function of the contract and the normalized key, so a replay mints the same node) | n/a: the key is computed in process, no I/O | n/a: the edge reads a field of the record the read already returned | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005` (the floor moves to scion-sdk 0.17, which carries the contract) |
| `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006` | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006` (planned: an unknown method refuses with a typed code naming the accepted methods) | n/a: the resource tools call the same generated client | n/a: each call is independent | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006` (planned: a method that fails changes nothing the vendor did not confirm) | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006` (planned: a read method is repeatable; a destructive method needs confirmation each time) | n/a: the vendor client timeout applies unchanged | n/a: no new credential is read | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006` (planned: the 254 endpoint tools are removed in the same release, with no alias) |
| `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007` | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007` (a served tool in no purpose or in two fails the profile check) | n/a: the row declares a static table; it holds no runtime state | n/a: the row declares a static table; it holds no runtime state | n/a: the row declares a static table; it holds no runtime state | n/a: reading a declaration is repeatable | n/a: the row sets no limit | n/a: the declaration holds no credential value | n/a: removing the row restores the prior declaration |
| `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R008` | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R008` (a served tool that states no effect fails the proving test) | n/a: the row declares a static table; it holds no runtime state | n/a: the row declares a static table; it holds no runtime state | n/a: the declaration and the served tools are read together by the proving test | n/a: reading a declaration is repeatable | n/a: the row sets no limit | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R008` (the effect declaration is what the caller's approval rules read) | n/a: removing the row restores the prior declaration |
