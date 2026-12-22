# CONN-MEALIE-MCP-CONNECTOR-CONTENT — Implementation tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. Tasks run producer first; a checked task has landed.

- [x] T001 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001 Default content.
- [x] T002 [US2] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002 The pack extends only the core ontology.
- [x] T003 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R003 Serve the scion-sdk 0.17 line: move the pin, relock, and bind the test.
- [ ] T004 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004 Serve the surface through the package aggregator: keep the declaration module as the re-export, keep the served surface byte-identical and bind the differential test.
- [x] T005 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005 Emit the peer edges of a recipe on the shared meal-nutrition contract and bind the tests.
- [x] T006 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R021 Serve `mealie_find_user`: exact lookup with group and household names.
- [x] T007 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R022 Serve `mealie_ensure_user`: named group and household, no administrator, unexposed password, idempotent.
- [x] T008 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R023 Mark the reset and invitation token results sensitive and bind the redaction test.
- [x] T009 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R024 Serve `mealie_remove_user`: destructive removal with an administrator guard and a household report.
- [x] T010 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R025 Declare every write destructive through the one import-time mechanism, close the two configuration reads behind allowlist models, declare the value-bearing tools, and bind the enumeration and model tests.
- [ ] T011 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.1 The connector states the recipe system role
- [ ] T012 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.2 Show a copy of the list of record
- [ ] T013 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.3 Read the foods that planned meals need
- [ ] T014 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.4 Mark a recipe as cooked
- [ ] T015 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.5 Find recipes by foods and nutrients
- [ ] T016 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.6 The planner prompt follows the declared order
- [ ] T017 [US1] CONN-MEALIE-MCP-CONNECTOR-CONTENT-R030 Emit the shopping-item-link peer edges of a recipe ingredient and a shopping-list item and bind the tests.
