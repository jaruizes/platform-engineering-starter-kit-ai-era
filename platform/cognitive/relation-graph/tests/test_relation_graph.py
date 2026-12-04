"""The relation graph answers the demo's questions about the shop (demo/shop).

The same tests run on the in-memory store and, with FALKORDB_URL (for
example redis://localhost:6379 with `docker run -p 6379:6379 falkordb/falkordb`),
on FalkorDB: both stores must give the same answers.
"""

import os
from pathlib import Path

import pytest
import yaml

from relation_graph import RelationGraph, UnknownNode, build
from relation_graph.store import MemoryStore

ROOT = Path(__file__).resolve().parents[4]
SHOP = ROOT / "demo" / "shop"


def shop_catalog():
    documents = []
    for info in sorted(SHOP.glob("*/catalog-info.yaml")):
        documents += [dict(d, repository=info.parent.name) for d in yaml.safe_load_all(info.read_text()) if d]
    return documents


def stores():
    yield pytest.param(MemoryStore, id="memory")
    url = os.environ.get("FALKORDB_URL")
    if url:
        from relation_graph.store import FalkorStore

        yield pytest.param(lambda: FalkorStore(url, "relation-graph-tests"), id="falkordb")


@pytest.fixture(params=list(stores()))
def graph(request):
    return RelationGraph(shop_catalog, store=request.param(), ttl=3600)


def by_name(entries):
    return {e["name"]: e for e in entries}


def test_the_catalog_becomes_a_graph_of_needs():
    graph = build(shop_catalog())
    kinds = {}
    for node in graph.nodes.values():
        kinds[node.kind] = kinds.get(node.kind, 0) + 1
    assert kinds["Feature"] == 3 and kinds["Component"] == 7
    edges = {(e.source, e.target): (e.kind, e.mode) for e in graph.edges}
    assert edges[("component:shop-orders", "api:shop-inventory-api")] == ("calls", "sync")
    assert edges[("api:shop-inventory-api", "component:shop-inventory")] == ("provided-by", "sync")
    assert edges[("component:shop-shipments", "api:order-paid")] == ("consumes", "async")
    assert edges[("api:order-paid", "component:shop-orders")] == ("published-by", "async")
    assert edges[("api:order-paid", "resource:shop-kafka")] == ("carried-by", "sync")
    assert edges[("component:shop-orders", "resource:shop-kafka")] == ("publishes-to", "buffered")
    assert edges[("component:shop-orders", "resource:shop-orders-db")] == ("uses", "sync")
    assert edges[("component:feature-comprar", "component:shop-inventory")] == ("realized-by", "sync")
    # The coding standards an agent reads are not a runtime dependency.
    assert not any("airesource" in e.target for e in graph.edges)


def test_a_deep_service_takes_down_purchases_but_not_tracking(graph):
    answer = graph.impact("shop-inventory")
    features = by_name(answer["features"])
    assert features["feature-comprar"]["severity"] == "down"
    assert features["feature-comprar"]["owner"] == "checkout"
    assert "Seguir mi envío" in answer["unaffectedFeatures"] or "feature-seguir-mi-envio" in answer["unaffectedFeatures"]
    components = by_name(answer["components"])
    assert components["shop-orders"]["severity"] == "down"
    assert components["shop-orders"]["path"] == ["shop-orders", "shop-inventory-api", "shop-inventory"]
    assert components["shop-web"]["severity"] == "down"
    # No new orders, no new shipments: degraded, not down.
    assert components["shop-shipments"]["severity"] == "degraded"
    assert {t["team"] for t in answer["teams"]} == {"checkout"}


def test_kafka_down_degrades_tracking_and_notices_and_orders_keep_selling(graph):
    answer = graph.impact("shop-kafka")
    features = by_name(answer["features"])
    assert features["feature-seguir-mi-envio"]["severity"] == "degraded"
    assert features["feature-recibir-avisos"]["severity"] == "degraded"
    assert "feature-comprar" not in features
    components = by_name(answer["components"])
    assert components["shop-orders"]["severity"] == "buffered"
    assert "outbox" in components["shop-orders"]["why"]
    assert components["shop-shipments"]["severity"] == "degraded"
    assert "shop-bff" not in components and "shop-web" not in components


def test_a_database_takes_its_service_and_its_features(graph):
    answer = graph.impact("shop-payments-db")
    assert by_name(answer["features"])["feature-comprar"]["severity"] == "down"
    assert by_name(answer["components"])["shop-payments"]["owner"] == "payments"
    assert {"payments", "checkout"} <= {t["team"] for t in answer["teams"]}


def test_a_feature_needs_its_path_its_resources_and_its_events(graph):
    needs = by_name(graph.needs("Seguir mi envío")["needs"])
    # Shipments has a fallback (the order is shown without its tracking); orders has none.
    assert needs["shop-shipments"]["ifItFails"] == "degraded"
    assert needs["shop-shipments-db"]["ifItFails"] == "degraded"
    assert needs["shop-kafka"]["ifItFails"] == "degraded"
    assert needs["shop-orders"]["ifItFails"] == "down"
    assert needs["shop-orders-db"]["ifItFails"] == "down"
    assert "shop-inventory" not in needs and "shop-payments" not in needs


def test_diagnosis_points_to_the_piece_that_is_down():
    graph = RelationGraph(shop_catalog, store=MemoryStore(), ttl=3600)

    def live(pieces):
        states = {p.ref: {"state": "up", "detail": "1/1 ready"} for p in pieces}
        states["component:shop-inventory"] = {"state": "down", "detail": "0 pods"}
        return states

    answer = graph.diagnose("Comprar", live)
    assert answer["candidates"][0]["name"] == "shop-inventory"
    assert answer["candidates"][0]["verdict"] == "likely cause"
    assert "shop-inventory" in answer["conclusion"]


def test_diagnosis_tells_a_cause_from_its_consequences():
    graph = RelationGraph(shop_catalog, store=MemoryStore(), ttl=3600)

    def live(pieces):
        states = {p.ref: {"state": "up"} for p in pieces}
        states["component:shop-inventory"] = {"state": "down", "detail": "not ready"}
        states["resource:shop-inventory-db"] = {"state": "down", "detail": "0 pods"}
        return states

    candidates = by_name(graph.diagnose("Comprar", live)["candidates"])
    assert candidates["shop-inventory-db"]["verdict"] == "likely cause"
    assert candidates["shop-inventory"]["verdict"] == "consequence of shop-inventory-db"


def test_diagnosis_without_live_state_lists_the_candidates():
    graph = RelationGraph(shop_catalog, store=MemoryStore(), ttl=3600)
    answer = graph.diagnose("Recibir avisos")
    assert "No live state" in answer["conclusion"]
    assert "shop-notifications" in by_name(answer["candidates"])


def test_search_by_meaning_of_the_words(graph):
    results = graph.search("¿quién gestiona el stock?")["results"]
    assert results[0]["name"] == "shop-inventory"
    shipping = [r["name"] for r in graph.search("envíos y seguimiento")["results"]]
    assert "shop-shipments" in shipping[:3]


def test_pieces_know_the_features_they_serve(graph):
    graph.sync()
    assert set(graph.describe("shop-bff")["features"]) == {"Comprar", "Seguir mi envío", "Recibir avisos"}
    assert graph.describe("shop-payments")["features"] == ["Comprar"]


def test_unknown_names_get_suggestions(graph):
    with pytest.raises(UnknownNode, match="shop-inventory"):
        graph.resolve("inventory")


def test_it_rebuilds_from_the_catalog_when_stale():
    documents = shop_catalog()
    now = [0.0]
    graph = RelationGraph(lambda: documents, store=MemoryStore(), ttl=60, clock=lambda: now[0])
    assert graph.summary()["nodes"]["Feature"] == 3
    documents.append({"kind": "Component", "metadata": {"name": "feature-devolver", "title": "Devolver"},
                      "spec": {"type": "feature", "owner": "checkout", "dependsOn": ["component:shop-orders"]}})
    assert graph.summary()["nodes"]["Feature"] == 3
    now[0] = 61
    assert graph.summary()["nodes"]["Feature"] == 4


def test_a_dependency_with_a_fallback_degrades_instead_of_breaking(graph):
    # The BFF shows the order without its shipment when shop-shipments fails
    # (annotation platform.starterkit.dev/optional-dependencies).
    answer = graph.impact("shop-shipments")
    features = by_name(answer["features"])
    assert features["feature-seguir-mi-envio"]["severity"] == "degraded"
    assert "fallback" in features["feature-seguir-mi-envio"]["why"]
    components = by_name(answer["components"])
    assert components["shop-bff"]["severity"] == "degraded"
    assert "shop-web" not in components
    assert "feature-comprar" in answer["unaffectedFeatures"]
    # Orders is not optional for tracking: without it the feature is down.
    assert by_name(graph.impact("shop-orders")["features"])["feature-seguir-mi-envio"]["severity"] == "down"
