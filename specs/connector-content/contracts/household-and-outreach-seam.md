# Contract — shared vocabulary, roles and write rules

Provider: arbora ARBORA-FLEET-R150.3
Provider: medulla MEDULLA-BUSINESS-OPS-R008.3
Provider: medulla MEDULLA-BUSINESS-OPS-R009.3
Provider: medulla MEDULLA-SRC-AUTH-R014.2
Provider: scion-sdk SCION-CONNECTOR-CONTROL-R995.1
Consumer: mealie-mcp CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.1
Consumer: mealie-mcp CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.2
Consumer: mealie-mcp CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.3
Consumer: mealie-mcp CONN-MEALIE-MCP-CONNECTOR-CONTENT-R026.5

## Wire shape

The connector maps its records to the engine classes named in the rows, states its system role on its data location and names the concept of each write tool through `operatesOn`. Values cross as tool results and pack records. The connector calls no other connector.

## Refusal codes

The connector passes the refusals of its upstream through the SDK. The engine and the host own `WRITE_TARGET_*`, `WRITE_NOT_AUTHORITY` and `MIRROR_WRITE_INVALID`.

## Authoritative types

The core ontology of the engine for the classes, and `DataLocation` and the sensitive result mark of the connector SDK.

## Test vectors

The planned tests named in requirements.md use recorded upstream answers with invented values.
