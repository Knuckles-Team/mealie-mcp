"""Native epistemic-graph ingestion for Mealie records (typed graph nodes).

CONCEPT:AU-KG.ingest.enterprise-source-extractor. The mealie-mcp package natively
pushes its data into the ONE epistemic-graph knowledge graph as **typed OWL nodes**
(``:Recipe``, ``:Ingredient``, ``:Food``, ``:Unit``, ``:RecipeCategory``, ``:Tag``,
``:RecipeTool``) + links, matching the classes federated by ``mealie_mcp.ontology``.

This is a thin mapper over the ``scion_sdk.ingest`` knowledge-ingest
facade (the generated EG client). Engine failures are explicit, and partial
writes are never acknowledged. Node ids follow ``mealie:<class>:<externalId>``.
"""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path
from typing import Any

from scion_sdk.ingest import (
    ChangeSet,
    ContractSource,
    Document,
    Entity,
    IngestError,
    KnowledgeIngest,
    Relationship,
    current_ingest,
)
from scion_sdk.links import (
    HAS_LINK_KEY,
    LINK_KEY_NODE_TYPE,
    LinkContractError,
    get_contract,
    key_node_id,
    normalize_key,
)

logger = logging.getLogger("mealie_mcp.kg")

_SOURCE = "mealie-mcp"
_DOMAIN = "mealie"
#: The local declaration the engine must have accepted: the connector's mappings.
_DECLARATION = Path(__file__).parent / "ontology" / "mappings" / "source.yaml"

#: The contract every binding of this connector runs under; its digest is the
#: SHA-256 of the shipped mapping declaration, so a changed declaration is
#: refused (``contract_not_accepted``) until the engine accepts the new one.
CONTRACT = ContractSource(digest=hashlib.sha256(_DECLARATION.read_bytes()).hexdigest())

_BINDING = CONTRACT.bind("mealie-mcp", _DOMAIN)

#: The recipe-to-nutrient join: a recipe is a peer, keyed by each nutrient its nutrition block states.
NUTRITION_CONTRACT = "meal-nutrition-link"
_CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def _to_entity(record: dict[str, Any]) -> Entity:
    return Entity(
        id=record.get("id"),
        node_type=record.get("node_type"),
        properties={k: v for k, v in record.items() if k not in ("id", "node_type")},
    )


def _to_relationship(record: dict[str, Any]) -> Relationship:
    props = {
        k: v for k, v in record.items() if k not in ("source", "target", "relationship")
    }
    return Relationship(
        source=record["source"],
        target=record["target"],
        relationship=record["relationship"],
        properties=props or None,
    )


def _to_document(record: dict[str, Any]) -> Document:
    return Document(
        id=record.get("id"),
        text=record.get("text", ""),
        title=record.get("title"),
        properties={
            k: v for k, v in record.items() if k not in ("id", "text", "title")
        },
    )


async def ingest_entities(
    entities: list[dict[str, Any]],
    relationships: list[dict[str, Any]] | None = None,
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Write typed OWL nodes (+ edges) into epistemic-graph.

    Nodes use ``node_type`` and relationships use ``relationship``. ``ingest``
    may be injected (tests) with a fake transport; otherwise the process-global
    service from :func:`scion_sdk.ingest.current_ingest` is used.
    """
    if not entities:
        raise IngestError("ingest_entities needs at least one entity")
    change_set = ChangeSet(
        entities=tuple(_to_entity(e) for e in entities),
        relationships=tuple(_to_relationship(r) for r in relationships or ()),
    )
    service = ingest or current_ingest()
    receipt = await service.submit(_BINDING, change_set)
    return {"nodes": receipt.affected_count, "edges": receipt.relationship_count}


async def ingest_documents(
    documents: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Write recipe text as canonical ``:Document`` nodes."""
    if not documents:
        raise IngestError("ingest_documents needs at least one document")
    change_set = ChangeSet(documents=tuple(_to_document(d) for d in documents))
    service = ingest or current_ingest()
    receipt = await service.submit(_BINDING, change_set)
    return {"nodes": receipt.affected_count, "edges": receipt.relationship_count}


# --- domain mappers --------------------------------------------------------------------


def _str_id(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def nutrient_name(key: str) -> str:
    """The nutrient name of one nutrition block key (``saturatedFatContent`` -> ``saturated-fat``)."""
    stem = key.removesuffix("Content")
    return _CAMEL_BOUNDARY.sub("-", stem).lower()


def _nutrient_links(
    recipe_node_id: str,
    nutrition: Any,
    seen_keys: set[str],
    refused: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The shared nutrient key nodes and ``hasLinkKey`` links of one recipe.

    One edge per key of the recipe's nutrition block that states a value. A key
    that is no nutrient name refuses that one edge (appended to ``refused``) and
    the recipe keeps its other edges.
    """
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    if not isinstance(nutrition, dict):
        return entities, relationships
    contract = get_contract(NUTRITION_CONTRACT)
    for key_name, value in nutrition.items():
        if value is None or str(value).strip() == "":
            continue
        try:
            key = normalize_key(contract, nutrient_name(str(key_name)))
        except LinkContractError as exc:
            logger.warning(
                "nutrient link key refused for %s: %s", recipe_node_id, exc.code
            )
            refused.append(f"{recipe_node_id}:{key_name}")
            continue
        key_id = key_node_id(contract, key)
        if key_id not in seen_keys:
            seen_keys.add(key_id)
            entities.append(
                {
                    "id": key_id,
                    "node_type": LINK_KEY_NODE_TYPE,
                    "contract": contract.name,
                    "key": key,
                }
            )
        relationships.append(
            {"source": recipe_node_id, "target": key_id, "relationship": HAS_LINK_KEY}
        )
    return entities, relationships


def map_recipe(
    recipe: dict[str, Any],
    *,
    seen_keys: set[str] | None = None,
    refused: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Map ONE Mealie recipe record → entities + relationships.

    Handles both the list-shaped summary (``get_recipes`` items) and the full
    single-recipe body (``get_recipes_slug``, which additionally carries
    ``recipeIngredient``). Returns ``(entities, relationships)``. A recipe that
    states nutrition values links to the shared nutrient key node of each one;
    refused keys are appended to ``refused``.
    """
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []

    rid = _str_id(recipe.get("id"))
    if rid is None:
        return entities, relationships
    recipe_node_id = f"mealie:recipe:{rid}"

    entities.append(
        {
            "id": recipe_node_id,
            "node_type": "Recipe",
            "name": recipe.get("name"),
            "slug": recipe.get("slug"),
            "description": recipe.get("description"),
            "recipeYield": recipe.get("recipeYield"),
            "prepTime": recipe.get("prepTime"),
            "cookTime": recipe.get("performTime") or recipe.get("cookTime"),
            "totalTime": recipe.get("totalTime"),
            "rating": recipe.get("rating"),
            "dateAdded": recipe.get("dateAdded"),
            "updated_at": recipe.get("updateAt") or recipe.get("dateUpdated"),
            "mealieId": rid,
            "externalToolId": rid,
        }
    )

    key_nodes, key_edges = _nutrient_links(
        recipe_node_id,
        recipe.get("nutrition"),
        set() if seen_keys is None else seen_keys,
        [] if refused is None else refused,
    )
    entities.extend(key_nodes)
    relationships.extend(key_edges)

    # household link (Person authorship via userId, household via householdId)
    hid = _str_id(recipe.get("householdId"))
    if hid is not None:
        entities.append(
            {"id": f"mealie:household:{hid}", "node_type": "Household", "mealieId": hid}
        )
        relationships.append(
            {
                "source": recipe_node_id,
                "target": f"mealie:household:{hid}",
                "relationship": "inHousehold",
            }
        )
    uid = _str_id(recipe.get("userId"))
    if uid is not None:
        entities.append(
            {"id": f"mealie:person:{uid}", "node_type": "Person", "mealieId": uid}
        )
        relationships.append(
            {
                "source": recipe_node_id,
                "target": f"mealie:person:{uid}",
                "relationship": "createdBy",
            }
        )

    for cat in recipe.get("recipeCategory") or []:
        cid = _str_id(cat.get("id")) if isinstance(cat, dict) else None
        if cid is None:
            continue
        entities.append(
            {
                "id": f"mealie:category:{cid}",
                "node_type": "RecipeCategory",
                "name": cat.get("name"),
                "slug": cat.get("slug"),
                "mealieId": cid,
            }
        )
        relationships.append(
            {
                "source": recipe_node_id,
                "target": f"mealie:category:{cid}",
                "relationship": "hasCategory",
            }
        )

    for tag in recipe.get("tags") or []:
        tid = _str_id(tag.get("id")) if isinstance(tag, dict) else None
        if tid is None:
            continue
        entities.append(
            {
                "id": f"mealie:tag:{tid}",
                "node_type": "Tag",
                "name": tag.get("name"),
                "slug": tag.get("slug"),
                "mealieId": tid,
            }
        )
        relationships.append(
            {
                "source": recipe_node_id,
                "target": f"mealie:tag:{tid}",
                "relationship": "hasTag",
            }
        )

    for tool in recipe.get("tools") or []:
        tlid = _str_id(tool.get("id")) if isinstance(tool, dict) else None
        if tlid is None:
            continue
        entities.append(
            {
                "id": f"mealie:tool:{tlid}",
                "node_type": "RecipeTool",
                "name": tool.get("name"),
                "slug": tool.get("slug"),
                "mealieId": tlid,
            }
        )
        relationships.append(
            {
                "source": recipe_node_id,
                "target": f"mealie:tool:{tlid}",
                "relationship": "usesTool",
            }
        )

    for ing in recipe.get("recipeIngredient") or []:
        if not isinstance(ing, dict):
            continue
        ref = _str_id(ing.get("referenceId")) or _str_id(ing.get("note")) or ""
        ing_id = f"mealie:ingredient:{rid}:{ref}" if ref else None
        food = ing.get("food") if isinstance(ing.get("food"), dict) else None
        unit = ing.get("unit") if isinstance(ing.get("unit"), dict) else None
        if ing_id is None:
            continue
        entities.append(
            {
                "id": ing_id,
                "node_type": "Ingredient",
                "note": ing.get("note"),
                "quantity": ing.get("quantity"),
                "display": ing.get("display"),
                "foodName": (food or {}).get("name"),
                "unitName": (unit or {}).get("name"),
            }
        )
        relationships.append(
            {
                "source": recipe_node_id,
                "target": ing_id,
                "relationship": "hasIngredient",
            }
        )
        if food and food.get("id") is not None:
            fid = _str_id(food.get("id"))
            entities.append(
                {
                    "id": f"mealie:food:{fid}",
                    "node_type": "Food",
                    "name": food.get("name"),
                    "mealieId": fid,
                }
            )
            relationships.append(
                {
                    "source": ing_id,
                    "target": f"mealie:food:{fid}",
                    "relationship": "usesFood",
                }
            )
        if unit and unit.get("id") is not None:
            unid = _str_id(unit.get("id"))
            entities.append(
                {
                    "id": f"mealie:unit:{unid}",
                    "node_type": "Unit",
                    "name": unit.get("name"),
                    "mealieId": unid,
                }
            )
            relationships.append(
                {
                    "source": ing_id,
                    "target": f"mealie:unit:{unid}",
                    "relationship": "measuredIn",
                }
            )

    return entities, relationships


async def ingest_recipes(
    recipes: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int] | None:
    """Map Mealie recipe records → typed nodes/links and ingest them in one pass.

    Best-effort: returns ``None`` when there is nothing to ingest or no engine
    is reachable, rather than raising out of the MCP tool handler.
    """
    all_entities: list[dict[str, Any]] = []
    all_relationships: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    refused: list[str] = []
    for recipe in recipes or []:
        if not isinstance(recipe, dict):
            continue
        ents, rels = map_recipe(recipe, seen_keys=seen_keys, refused=refused)
        all_entities.extend(ents)
        all_relationships.extend(rels)
    if not all_entities:
        return None
    try:
        written = await ingest_entities(all_entities, all_relationships, ingest=ingest)
        return {**written, "link_refusals": len(refused)}
    except IngestError:
        logger.warning("mealie KG ingest unavailable; skipping ingest_recipes")
        return None
