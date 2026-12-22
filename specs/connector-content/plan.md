# CONN-MEALIE-MCP-CONNECTOR-CONTENT — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Summary

This plan states how `mealie-mcp` delivers the rows of `CONN-MEALIE-MCP-CONNECTOR-CONTENT`. The live caller is the `mealie-mcp` console script. The owner is the `mealie_mcp` package. The rows reuse the `scion-sdk` helpers and add no second authority. The plan changes no runtime code.

## Technical Context

- **Language/Version**: Python >=3.12
- **Primary Dependencies**: scion-sdk[mcp]>=0.6.4,<0.7.0; fastmcp; further pins in `pyproject.toml` (scion-sdk[mcp]>=0.6.4,<0.7.0, requests>=2.34.2)
- **Storage**: N/A, the connector keeps no store of its own
- **Testing**: pytest; each row names the proving test as `path::name`
- **Target Platform**: Linux container and stdio or streamable HTTP MCP clients
- **Project Type**: connector
- **Performance Goals**: N/A, the vendor service sets the latency
- **Constraints**: vendor calls go through the SDK governed client; no connector-local transport
- **Scale/Scope**: 2 active row(s) in this spec

## Constitution Check

- Organization constitution 1.5.0, spec-first change: pass. Every behaviour is a row of this spec with a bound or planned test.
- Repository article R-I, connector scope: pass. The rows stay inside this connector's one external system and reuse the SDK for shared capabilities.

## Project Structure

- `pyproject.toml` (existing)
- `mealie_mcp/__init__.py` (existing)
- `tests/test_default_content_surfaces.py` (new, planned)

## Phase 0: Research

No unknowns. Every row names its code and test; the caller chain of each row was read from the code.

## Phase 1: Design

### Summary

This plan states how `mealie-mcp` delivers the rows of `CONN-MEALIE-MCP-CONNECTOR-CONTENT`. The live caller is the `mealie-mcp` console script. The owner is the `mealie_mcp` package. The rows reuse the `scion-sdk` helpers and add no second authority. The plan changes no runtime code.

### Technical Context

- **Language/Version**: Python >=3.12
- **Primary Dependencies**: scion-sdk[mcp]>=0.6.4,<0.7.0; fastmcp; further pins in `pyproject.toml` (scion-sdk[mcp]>=0.6.4,<0.7.0, requests>=2.34.2)
- **Storage**: N/A, the connector keeps no store of its own
- **Testing**: pytest; each row names the proving test as `path::name`
- **Target Platform**: Linux container and stdio or streamable HTTP MCP clients
- **Project Type**: connector
- **Performance Goals**: N/A, the vendor service sets the latency
- **Constraints**: vendor calls go through the SDK governed client; no connector-local transport
- **Scale/Scope**: 2 active row(s) in this spec

### Constitution Check

- Organization constitution 1.5.0, spec-first change: pass. Every behaviour is a row of this spec with a bound or planned test.
- Repository article R-I, connector scope: pass. The rows stay inside this connector's one external system and reuse the SDK for shared capabilities.

### Project Structure

- `pyproject.toml` (existing)
- `mealie_mcp/__init__.py` (existing)
- `tests/test_default_content_surfaces.py` (new, planned)

### Phase 0: Research

No unknowns. Every row names its code and test; the caller chain of each row was read from the code.

### Phase 1: Design

### Summary

This plan states how `mealie-mcp` delivers the rows of `CONN-MEALIE-MCP-CONNECTOR-CONTENT`. The live caller is the `mealie-mcp` console script. The owner is the `mealie_mcp` package. The rows reuse the `scion-sdk` helpers and add no second authority. The plan changes no runtime code.

### Technical Context

- **Language/Version**: Python >=3.12
- **Primary Dependencies**: scion-sdk[mcp]>=0.6.4,<0.7.0; fastmcp; further pins in `pyproject.toml` (scion-sdk[mcp]>=0.6.4,<0.7.0, requests>=2.34.2)
- **Storage**: N/A, the connector keeps no store of its own
- **Testing**: pytest; each row names the proving test as `path::name`
- **Target Platform**: Linux container and stdio or streamable HTTP MCP clients
- **Project Type**: connector
- **Performance Goals**: N/A, the vendor service sets the latency
- **Constraints**: vendor calls go through the SDK governed client; no connector-local transport
- **Scale/Scope**: 2 active row(s) in this spec

### Constitution Check

- Organization constitution 1.5.0, spec-first change: pass. Every behaviour is a row of this spec with a bound or planned test.
- Repository article R-I, connector scope: pass. The rows stay inside this connector's one external system and reuse the SDK for shared capabilities.

### Project Structure

- `pyproject.toml` (existing)
- `mealie_mcp/__init__.py` (existing)
- `tests/test_default_content_surfaces.py` (new, planned)

### Phase 0: Research

No unknowns. Every row names its code and test; the caller chain of each row was read from the code.

### Phase 1: Design

### Summary

This plan states how `mealie-mcp` delivers the rows of `CONN-MEALIE-MCP-CONNECTOR-CONTENT`. The live caller is the `mealie-mcp` console script. The owner is the `mealie_mcp` package. The rows reuse the `scion-sdk` helpers and add no second authority. The plan changes no runtime code.

### Technical Context

- **Language/Version**: Python >=3.12
- **Primary Dependencies**: scion-sdk[mcp]>=0.6.4,<0.7.0; fastmcp; further pins in `pyproject.toml` (scion-sdk[mcp]>=0.6.4,<0.7.0, requests>=2.34.2)
- **Storage**: N/A, the connector keeps no store of its own
- **Testing**: pytest; each row names the proving test as `path::name`
- **Target Platform**: Linux container and stdio or streamable HTTP MCP clients
- **Project Type**: connector
- **Performance Goals**: N/A, the vendor service sets the latency
- **Constraints**: vendor calls go through the SDK governed client; no connector-local transport
- **Scale/Scope**: 2 active row(s) in this spec

### Constitution Check

- Organization constitution 1.5.0, spec-first change: pass. Every behaviour is a row of this spec with a bound or planned test.
- Repository article R-I, connector scope: pass. The rows stay inside this connector's one external system and reuse the SDK for shared capabilities.

### Project Structure

- `pyproject.toml` (existing)
- `mealie_mcp/__init__.py` (existing)
- `tests/test_default_content_surfaces.py` (new, planned)

### Phase 0: Research

No unknowns. Every row names its code and test; the caller chain of each row was read from the code.

### Phase 1: Design

### Architecture

`pyproject.toml` declares `mealie-mcp` as the connector identity. `create_mcp_server` resolves the packaged content of `mealie_mcp` from it.

### Phase 2: Task approach

`tasks.md` holds one task per row, producer first. Rows that depend on none run in parallel. A task is checked when its `Spec:` trailer is on the default branch.

### Complexity Tracking

None. The constitution check passed.

### Build contract

- `pre-commit run --all-files` runs ruff check, ruff format, the shared `connector-standard`, `spec`, `secrets` and `dependency-readiness` gates at the pinned shared revision.
- `uv run pytest tests` runs the proving tests; the shared complexity, duplication and KISS gates apply their org thresholds and this repository sets no local override.
- A change adds no scanner suppression and no duplicate implementation of an SDK helper.

### Production caller chain

- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`: `mealie-mcp` in `pyproject.toml` runs `scion_sdk.cli:serve`, which builds the server from the `scion_sdk.connector` entry point `mealie_mcp:connector` (`mealie_mcp/__init__.py:6`); the SDK `Connector` then lists the packaged skills, ontology and prompts.

### Cross-repo seams

None. The rows depend only on the published `scion-sdk` package, which the connector imports.

### Phase 2: Task approach

`tasks.md` holds one task per row, producer first. Rows that depend on none run in parallel. A task is checked when its `Spec:` trailer is on the default branch.

### Complexity Tracking

None. The constitution check passed.

### Build contract

- `pre-commit run --all-files` runs ruff check, ruff format, the shared `connector-standard`, `spec`, `secrets` and `dependency-readiness` gates at the pinned shared revision.
- `uv run pytest tests` runs the proving tests; the shared complexity, duplication and KISS gates apply their org thresholds and this repository sets no local override.
- A change adds no scanner suppression and no duplicate implementation of an SDK helper.

### Production caller chain

- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`: `mealie-mcp` in `pyproject.toml` runs `scion_sdk.cli:serve`, which builds the server from the `scion_sdk.connector` entry point `mealie_mcp:connector` (`mealie_mcp/__init__.py:6`); the SDK `Connector` then lists the packaged skills, ontology and prompts.

### Cross-repo seams

None. The rows depend only on the published `scion-sdk` package, which the connector imports.

### Phase 2: Task approach

`tasks.md` holds one task per row, producer first. Rows that depend on none run in parallel. A task is checked when its `Spec:` trailer is on the default branch.

### Complexity Tracking

None. The constitution check passed.

### Build contract

- `pre-commit run --all-files` runs ruff check, ruff format, the shared `connector-standard`, `spec`, `secrets` and `dependency-readiness` gates at the pinned shared revision.
- `uv run pytest tests` runs the proving tests; the shared complexity, duplication and KISS gates apply their org thresholds and this repository sets no local override.
- A change adds no scanner suppression and no duplicate implementation of an SDK helper.

### Production caller chain

- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`: `mealie-mcp` in `pyproject.toml` runs `scion_sdk.cli:serve`, which builds the server from the `scion_sdk.connector` entry point `mealie_mcp:connector` (`mealie_mcp/__init__.py:6`); the SDK `Connector` then lists the packaged skills, ontology and prompts.

### Cross-repo seams

None. The rows depend only on the published `scion-sdk` package, which the connector imports.

### The recipe system serves the household loop (CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026)

- **Owner:** this connector; the change sits in `mealie_mcp/household_tools.py` (new).
- **Cohesion:** one module `mealie_mcp/household_tools.py`, pure mapping functions beside thin tools, no state.
- **Dependency direction:** The tools call the client methods, and the client calls the SDK transport. Nothing imports another connector.
- **Interface depth:** 6 rows, each with one small tool contract or one packaged file. Call sites: the served tools and their tests.
- **Special cases:** None beyond the typed refusals of the rows.
- **State:** None. The upstream system holds every record.
- **Environment:** Offline tests with recorded answers; one live read needs the settings of the connector.

## Phase 2: Task approach

`tasks.md` holds one task per row, producer first. Rows that depend on none run in parallel. A task is checked when its `Spec:` trailer is on the default branch.

The tasks of `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026` follow the row order: declaration first, tools next, the packaged prompt last.

## Complexity Tracking

None. The constitution check passed.

## Build contract

- `pre-commit run --all-files` runs ruff check, ruff format, the shared `connector-standard`, `spec`, `secrets` and `dependency-readiness` gates at the pinned shared revision.
- `uv run pytest tests` runs the proving tests; the shared complexity, duplication and KISS gates apply their org thresholds and this repository sets no local override.
- A change adds no scanner suppression and no duplicate implementation of an SDK helper.

## Production caller chain

- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R001`: `mealie-mcp` in `pyproject.toml` runs `scion_sdk.cli:serve`, which builds the server from the `scion_sdk.connector` entry point `mealie_mcp:connector` (`mealie_mcp/__init__.py:6`); the SDK `Connector` then lists the packaged skills, ontology and prompts.
- `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R002`: the ontology loader reads `mealie_mcp/ontology/` at server start; the engine imports the served pack and finds no redeclared core term.

The rows of `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026` start at the host call, reach the served tool and end at the client method that each row names.

## Cross-repo seams

- Seam: the shared item key of ingredients and list items: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R030`. Contract: [shopping-item-link.md](contracts/shopping-item-link.md).
- Contract — shared vocabulary, roles and write rules: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.1`. Contract: [household-and-outreach-seam.md](contracts/household-and-outreach-seam.md).
- meal-nutrition-link: recipe peer: `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R005`. Contract: [meal-nutrition-link.md](contracts/meal-nutrition-link.md).
- Seam: the surface aggregator read (PIPE-GATES-R014.17): `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004`. Contract: [surface-aggregator-read.md](contracts/surface-aggregator-read.md).

The rows depend only on the published `scion-sdk` package, which the connector imports.
