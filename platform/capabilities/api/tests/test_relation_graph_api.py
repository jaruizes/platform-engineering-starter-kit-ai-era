"""The relation graph through the platform API: the same answers for the portal, the CLI, the
assistant and the MCP server, with live state only where the person may look."""

import pytest
import yaml
from relation_graph import RelationGraph
from relation_graph.store import MemoryStore

from .conftest import ROOT, environment
from .test_server import bearer, client


def shop_catalog():
    documents = []
    for info in sorted((ROOT / "demo/shop").glob("*/catalog-info.yaml")):
        documents += [d for d in yaml.safe_load_all(info.read_text()) if d]
    return documents


@pytest.fixture
def api(platform):
    platform.relations = RelationGraph(shop_catalog, store=MemoryStore(), ttl=3600)
    platform.cluster.environments["shop"] = environment("shop", "checkout", "marta")
    down = {"shop-inventory"}
    platform.cluster.workload_state = lambda namespace, workload: (
        {"state": "down", "detail": "no pods running"} if workload in down
        else {"state": "up", "detail": f"1/1 pods ready in {namespace}"})
    return client(platform)


def test_what_breaks_if_a_deep_service_fails(api):
    answer = api.get("/v1/relation-graph/impact", params={"name": "shop-inventory"}, headers=bearer("marta")).json()
    assert [f["title"] for f in answer["features"]] == ["Comprar"]
    assert answer["features"][0]["severity"] == "down"
    assert "checkout" in {t["team"] for t in answer["teams"]}


def test_diagnosis_uses_live_state_of_the_persons_environments(api):
    answer = api.get("/v1/relation-graph/diagnosis", params={"name": "Comprar"}, headers=bearer("marta")).json()
    assert answer["candidates"][0]["name"] == "shop-inventory"
    assert answer["candidates"][0]["verdict"] == "likely cause"


def test_no_live_state_outside_the_persons_teams(api, monkeypatch):
    from .test_server import TOKENS

    monkeypatch.setitem(TOKENS, "luis", {"azp": "platformctl", "preferred_username": "luis", "groups": ["payments"],
                                         "client_kind": "person"})
    answer = api.get("/v1/relation-graph/diagnosis", params={"name": "Comprar"}, headers=bearer("luis")).json()
    assert {c["state"] for c in answer["candidates"]} == {"unknown"}
    assert "not one of your teams" in answer["candidates"][0]["detail"]


def test_agents_ask_the_same_graph(api):
    answer = api.get("/v1/relation-graph/needs", params={"name": "Seguir mi envío"},
                     headers=bearer("martas-agent")).json()
    assert "shop-shipments" in {n["name"] for n in answer["needs"]}


def test_search_and_pieces(api):
    found = api.get("/v1/relation-graph/search", params={"q": "stock"}, headers=bearer("marta")).json()
    assert found["results"][0]["name"] == "shop-inventory"
    piece = api.get("/v1/relation-graph/pieces/shop-orders", headers=bearer("marta")).json()
    assert {"shop-inventory-api", "shop-payments-api", "shop-orders-db"} <= {n["name"] for n in piece["needs"]}
    summary = api.get("/v1/relation-graph", headers=bearer("marta")).json()
    assert summary["nodes"]["Feature"] == 3 and summary["backend"] == "memory"


def test_unknown_pieces_and_missing_names(api):
    assert api.get("/v1/relation-graph/impact", params={"name": "nope"}, headers=bearer("marta")).status_code == 404
    assert api.get("/v1/relation-graph/impact", headers=bearer("marta")).status_code == 422
    assert api.get("/v1/relation-graph/impact", params={"name": "shop-orders"}).status_code == 401
