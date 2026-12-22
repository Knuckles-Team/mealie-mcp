# CONN-MEALIE-MCP-CONNECTOR-CONTENT — The connector serves its packaged content

Owner: mealie-mcp. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `mealie-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Delivery mapping

Component: mealie-mcp connector
Part: conn.home.mealie-mcp — mealie-mcp

Code: ../../mealie_mcp/__init__.py

## Why a new spec

Searched `specs/` of `mealie-mcp` with `git grep` for the terms of this spec. No other spec of this repository owns the capability, so this spec owns it.

## User Scenarios & Testing

### User Story 1 - Default content (Priority: P1)

The fleet operator and the engine rely on this behaviour of `mealie-mcp`: `pyproject.toml` declares `mealie-mcp` as the single `agent_connector_sdk.connector` entry point. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `mealie-mcp` connector built from the default branch, **When** `tests/test_default_content_surfaces.py::test_default_content_surfaces` runs, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.

### User Story 2 - The pack extends only the core ontology (Priority: P1)

The fleet operator and the engine rely on this behaviour of ``: its pack adds terms under the core ontology and declares no second copy of a core term. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `` connector built from the default branch, **When** `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` runs, **Then** the served Turtle declares none of the listed core terms.

### User Story 3 - Cook from the plan and keep one list (Priority: P1)

A person plans meals, shops from one list and marks a meal as cooked.

**Acceptance Scenarios**:

1. **Given** a list of record in another system, **When** the copy runs twice, **Then** the second run changes nothing (`CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.2`).
2. **Given** a plan of 7 days, **When** the needs are read, **Then** each food returns with its quantity and unit (`CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.3`).

### Edge Cases

- The vendor service is unreachable or rejects the credential: the connector returns the SDK typed error and never a partial result.
- An argument outside the documented inputs is refused with the SDK typed refusal and causes no effect on the vendor service.
- A food with two units in one plan returns two lines (`CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.3`).

## Requirements

- **FR-001**: Default content. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`.
- **FR-002**: The pack extends only the core ontology. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002`.
- **FR-003**: The connector serves a person's account lifecycle: exact find, an ensure in a named group and household with no exposed password, sensitive tokens, and removal as the only way to end access. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R021`, `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R022`, `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R023`, `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024`.
- **FR-004**: Every tool's effect is declared and every configuration read returns a closed model: every read tool returning configuration or credential-capable data has a closed named output model; value-bearing tools are destructive; every write tool is explicitly declared destructive. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025`.
- **FR-005**: The recipe system copies the list of record, states plan needs and marks cooked recipes. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`.
- **SC-002**: The served Turtle declares none of the listed core terms. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002`.
- **SC-003**: A copy run never changes an item that a person added. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.2`.

## Assumptions

- The `mealie-mcp` package keeps the entry point and module layout named in the rows.
- The shared SDK supplies the transport, authentication, retry and certification helpers the rows reuse.

## Cross-connector use cases

The recipe classes join with the classes other fleet connectors serve through the shared key of the `meal-nutrition-link` contract.

### CQ-1 Which recipes supply the nutrients a person's target requires?

- Join keys: mealie-mcp serves Recipe nutrition, wger-agent serves NutritionTarget, world-reference-mcp serves nutrient reference data
- OWL: Ingredient hasLinkKey LinkKey; NutritionTarget hasLinkKey LinkKey; core:requiresNutrient is derived over the shared key node
- SHACL: every nutrient key matches nutrient:<lower-case-hyphenated name>
- UQL: SELECT ?r ?g WHERE { ?r core:requiresNutrient ?n . ?g core:requiresNutrient ?n }

### CQ-2 Which meal plan entries cover a daily nutrient summary?

- Join keys: mealie-mcp serves MealPlan, wger-agent serves MealEntry and DailyNutrientSummary, world-reference-mcp serves nutrient reference data
- OWL: MealPlan hasLinkKey LinkKey; DailyNutrientSummary hasLinkKey LinkKey
- SHACL: two peers of one nutrient reach the same linkkey node id
- UQL: SELECT ?p ?s WHERE { ?p core:hasLinkKey ?k . ?s core:hasLinkKey ?k . FILTER(?p != ?s) }

### CQ-3 Which nutrients does a recipe carry that no target tracks?

- Join keys: mealie-mcp serves Ingredient, wger-agent serves NutritionTarget, world-reference-mcp serves nutrient reference data
- OWL: Ingredient hasLinkKey LinkKey; NutritionTarget hasLinkKey LinkKey
- SHACL: a nutrient key names at most one key node
- UQL: SELECT ?k WHERE { ?i core:hasLinkKey ?k . FILTER NOT EXISTS { ?g a core:Goal ; core:hasLinkKey ?k } }

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001` | plan.md Production caller chain | T-001 | tests/test_default_content_surfaces.py::test_default_content_surfaces |
| FR-002 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002` | plan.md Production caller chain | T-002 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |
| FR-003 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R021`, `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R022`, `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R023`, `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024` | [plan.md](plan.md) | `tests/test_person_lifecycle.py::test_find_user_is_exact_and_names_group_and_household` | [test-spec.md](test-spec.md) |
| FR-004 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025` | [plan.md](plan.md) | `tests/test_closed_config_models.py::test_the_config_reads_return_closed_models_with_exact_fields` | [test-spec.md](test-spec.md) |

## Overlap check

Considered: the stock connector `grocy-connector` (it holds stock and the list of record, and its recipe part is not the recipe system of the household), the fitness connector `wger-agent` (it holds foods for a diary and no recipes) and the food source connector `cornucopia-connector` (it holds offers and product facts). None manages recipes and meal plans, so this connector keeps them.
