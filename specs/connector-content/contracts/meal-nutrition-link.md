# meal-nutrition-link: recipe peer

Provider: scion-sdk SCION-SOURCE-INGEST-R926.20
Consumer: mealie-mcp CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004

## Wire shape

A recipe record emits one `hasLinkKey` relationship to the shared key node `linkkey:meal-nutrition-link:nutrient:<name>`. The node carries `contract` = `meal-nutrition-link` and `key`. The nutrient name is lower-case with spaces and underscores as hyphens (protein, vitamin-d, sodium). The role is peer.

## Refusal codes

- `LINK_KEY_INVALID`: the field the key is read from is no usable key for the contract. The connector refuses that one edge, counts it in the run report and still writes the record.
- `LINK_ROLE_CLASS_MISMATCH`: the declared role or record type is not one the contract lists for it. The declaration refuses at load, before any sync.

## Authoritative types

- `scion_sdk/links/entries.py` in scion-sdk: the `meal-nutrition-link` contract entry, its classes and its derived property.
- `scion_sdk/links/keys.py` in scion-sdk: the key function the contract names.
- `scion_sdk/manifest/sources.py` in scion-sdk: `EdgeSpec`.

## Test vectors

- `tests/links/fixtures/meal_nutrition.json` in scion-sdk: the recorded pair of the contract.
- `tests/test_link_emission.py` in this repository.
