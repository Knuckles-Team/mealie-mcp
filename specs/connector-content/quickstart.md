# CONN-MEALIE-MCP-CONNECTOR-CONTENT — Quickstart

## Scenario

The connector states its role, shows the shopping list of record, reads what a meal plan needs, marks a cooked recipe and finds recipes by foods and nutrients.

## The recipe system serves the household loop

The planned tests of `CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026` run with recorded answers:

```sh
uv run pytest tests/test_household_cooked.py tests/test_household_mirror.py tests/test_household_reads.py tests/test_household_role.py
```
