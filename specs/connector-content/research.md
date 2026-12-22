# CONN-MEALIE-MCP-CONNECTOR-CONTENT — Research

## Grounding

- Lists: `mealie_mcp/api/api_client_households.py:559` creates items in bulk.
- Cooked mark: `mealie_mcp/api/api_client_recipes.py:254` (`update_last_made`).
- Locations: `mealie_mcp/connector_contracts.py:5085` holds the data locations without a role.

## Assumptions

- A-1: A shopping item of the service keeps free `extras` that a caller sets. Status: decided D-2. Decision: the recorded API answer of the pinned service version proves it in the test of `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.2`; without it the copy keeps the source reference in the note text.

## Gap sweep

- crud: n/a: the connector stores no record
- consumers: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.6`
- config: n/a: no new setting
- docs: n/a: the tool descriptions and the README table document the tools
- observability: n/a: the SDK records each call without its values
- security-privacy: n/a: recipes and lists hold no health value; the target of a person never reaches this connector
- performance: n/a: bounded pages under the SDK limits
- deploy: n/a: a connector release carries it
- non-goals: n/a: the connector ranks no recipe and reads no stock

## Contradictions

- same-repo: none found
- cross-repo-index: none found
- constitution: none found
- ecosystem-boundaries: none found

## Decisions

- D-1: The connector copies the list and never decides which list is the record.
- D-2: The source reference sits in `extras` of the item.
- D-3: Design of `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026`: one module `mealie_mcp/household_tools.py`, pure mapping functions beside thin tools, no state.

## Alternatives

- A direct call to the stock system. Rejected: a connector has one external system.

## Review

- Author: spec group home
- Reviewer: pending
