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

### Edge Cases

- The vendor service is unreachable or rejects the credential: the connector returns the SDK typed error and never a partial result.
- An argument outside the documented inputs is refused with the SDK typed refusal and causes no effect on the vendor service.

## Requirements

- **FR-001**: Default content. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`.
- **FR-002**: The pack extends only the core ontology. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002`.
- **FR-003**: Mealie Culinary Specialist agent. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006`.
- **FR-004**: Household administrator agent: manage the households, groups, backups and accounts of the Mealie server. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007`.
- **FR-005**: Meal planner agent: plan the week's meals and keep the shopping lists current. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R008`.
- **FR-006**: Recipe browser agent: find recipes for a visitor from the public explore pages. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R009`.
- **FR-007**: Recipe curator agent. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R010`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`.
- **SC-002**: The served Turtle declares none of the listed core terms. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002`.
- **SC-003**: The prompt `culinary_specialist` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006`.
- **SC-004**: The prompt `mealie-household-administrator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007`.
- **SC-005**: The prompt `mealie-meal-planner` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R008`.
- **SC-006**: The prompt `mealie-recipe-browser` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R009`.
- **SC-007**: The prompt `mealie-recipe-curator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R010`.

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
| FR-003 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R006` | [plan.md](plan.md) | T-003 | [test-spec.md](test-spec.md) |
| FR-004 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007` | [plan.md](plan.md) | T-004 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R008` | [plan.md](plan.md) | T-005 | [test-spec.md](test-spec.md) |
| FR-006 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R009` | [plan.md](plan.md) | T-006 | [test-spec.md](test-spec.md) |
| FR-007 | `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R010` | [plan.md](plan.md) | T-007 | [test-spec.md](test-spec.md) |
