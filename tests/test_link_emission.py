"""A recipe is a peer of the shared nutrient keys (CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from scion_sdk.ingest import AcceptedContract, KnowledgeIngest
from scion_sdk.links import (
    declaration_problem,
    get_contract,
    key_node_id,
    normalize_key,
)

from mealie_mcp.kg_ingest import (
    CONTRACT,
    NUTRITION_CONTRACT,
    ingest_recipes,
    map_recipe,
    nutrient_name,
)

LINK = get_contract("meal-nutrition-link")
RELATION = "connector:mealie-mcp#relations/Recipe/hasLinkKey"


def _node(name: str) -> str:
    return key_node_id(LINK, normalize_key(LINK, name))


class _Transport:
    def __init__(self) -> None:
        self.requests: list[Any] = []

    async def accepted_contract(self, _connector: str) -> AcceptedContract:
        return AcceptedContract(CONTRACT.digest)

    async def source_status(self, connector: str, stream: str) -> Any:
        return SimpleNamespace(
            connector=connector, stream=stream, accepted_checkpoint=None
        )

    async def submit(self, request: Any) -> Any:
        self.requests.append(request)
        return SimpleNamespace(
            affected_count=len(request.records),
            relationship_count=len(request.relationships),
        )


def _recipe(rid: str, nutrition: Any) -> dict[str, Any]:
    return {"id": rid, "name": rid, "nutrition": nutrition}


@pytest.mark.spec("CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004")
def test_the_recipe_class_is_a_peer_of_the_contract() -> None:
    assert (
        declaration_problem(NUTRITION_CONTRACT, "peer", "Recipe", "hasLinkKey") is None
    )


@pytest.mark.spec("CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004")
def test_nutrition_block_keys_become_nutrient_names() -> None:
    assert nutrient_name("proteinContent") == "protein"
    assert nutrient_name("saturatedFatContent") == "saturated-fat"
    assert nutrient_name("calories") == "calories"


@pytest.mark.spec("CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004")
def test_a_recipe_carries_one_normalized_key_per_stated_nutrient() -> None:
    nutrition = {
        "calories": "450",
        "proteinContent": "30",
        "sodiumContent": "700",
        "fatContent": None,
        "fiberContent": "",
    }
    entities, relationships = map_recipe(_recipe("r-1", nutrition))
    keys = {e["id"]: e for e in entities if e["node_type"] == "LinkKey"}
    assert set(keys) == {_node("calories"), _node("protein"), _node("sodium")}
    assert keys[_node("protein")]["key"] == "nutrient:protein"
    assert keys[_node("protein")]["contract"] == "meal-nutrition-link"
    assert {
        (r["source"], r["target"])
        for r in relationships
        if r["relationship"] == "hasLinkKey"
    } == {("mealie:recipe:r-1", node) for node in keys}


@pytest.mark.spec("CONN-MEALIE-MCP-CONNECTOR-CONTENT-R004")
async def test_the_ingest_shares_one_node_and_counts_refusals() -> None:
    transport = _Transport()
    result = await ingest_recipes(
        [
            _recipe("r-1", {"proteinContent": "30"}),
            _recipe("r-2", {"proteinContent": "12", "9Content": "1"}),
        ],
        ingest=KnowledgeIngest(transport, loop=None),
    )
    assert result is not None and result["link_refusals"] == 1
    request = transport.requests[0]
    assert [
        r.record_id for r in request.records if r.record_id.startswith("linkkey:")
    ] == [_node("protein")]
    assert {
        (r.source.record_id, r.target.record_id)
        for r in request.relationships
        if r.relation_reference == RELATION
    } == {
        ("mealie:recipe:r-1", _node("protein")),
        ("mealie:recipe:r-2", _node("protein")),
    }
    assert {"mealie:recipe:r-1", "mealie:recipe:r-2"} <= {
        r.record_id for r in request.records
    }
