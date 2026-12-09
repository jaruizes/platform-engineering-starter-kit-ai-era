"""The relation graph as the platform uses it: kept in sync with the catalog,
asked by name.

    graph = RelationGraph(source=git.catalog_documents)    # FalkorDB with FALKORDB_URL
    graph.impact("shop-inventory")       # what breaks if it fails, and who owns it
    graph.needs("Comprar")               # what a feature or a component needs
    graph.diagnose("Comprar", live)      # what could be failing, ranked with live state
    graph.search("¿quién gestiona el stock?")

It rebuilds itself from the catalog when it is older than `ttl` seconds (or
on sync()), so a new dependsOn in a repository is in the answers within a
minute, without anyone loading anything.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Any, Callable

from . import analysis
from .embeddings import Embedder, from_environment
from .model import Graph, Node, build
from .store import MemoryStore, Store, words

log = logging.getLogger(__name__)

LiveState = Callable[[list[Node]], dict[str, dict[str, Any]]]


class UnknownNode(LookupError):
    """There is no such piece in the catalog."""


def store_from_environment() -> tuple[Store, str]:
    url = os.environ.get("FALKORDB_URL")
    if not url:
        return MemoryStore(), "FALKORDB_URL is not set: the graph lives in the platform API's memory."
    try:
        from .store import FalkorStore

        store = FalkorStore(url, os.environ.get("RELATION_GRAPH_NAME", "platform"))
        store.db.connection.ping()
        return store, ""
    except Exception as err:  # noqa: BLE001 - the platform keeps answering without FalkorDB
        log.warning("FalkorDB is not reachable at %s: %s", url, err)
        return MemoryStore(), f"FalkorDB is not reachable ({err}): the graph lives in the platform API's memory."


class RelationGraph:
    def __init__(self, source: Callable[[], list[dict[str, Any]]], store: Store | None = None,
                 embedder: Embedder | None = None, ttl: float | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.source = source
        self.note = ""
        if store is None:
            store, self.note = store_from_environment()
            embedder = embedder or from_environment()
        self.store = store
        self.embedder = embedder
        self.ttl = float(os.environ.get("RELATION_GRAPH_TTL", "60")) if ttl is None else ttl
        self.clock = clock
        self.graph = Graph()
        self.synced_at: float | None = None
        self.synced_wall: float | None = None
        self.lock = threading.Lock()

    # --- Keeping it in sync ------------------------------------------------------------------

    def sync(self) -> dict[str, Any]:
        """Rebuilds the graph from the catalog."""
        with self.lock:
            graph = build(self.source())
            memory = MemoryStore()
            memory.load(graph)
            # Which features each piece serves: part of what it means, for search and for answers.
            for feature in [n for n in graph.nodes.values() if n.kind == "Feature"]:
                for hit in analysis.worst(memory.paths_from(feature.ref), graph, -1).values():
                    label = feature.title or feature.name
                    if label not in graph.nodes[hit.ref].features:
                        graph.nodes[hit.ref].features.append(label)
            vectors = None
            if self.embedder:
                try:
                    refs = [r for r, n in graph.nodes.items() if n.kind in ("Component", "Feature", "Resource", "API")]
                    vectors = dict(zip(refs, self.embedder.embed([graph.nodes[r].text() for r in refs])))
                except Exception as err:  # noqa: BLE001 - text search still works
                    log.warning("No embeddings for the relation graph: %s", err)
            self.store.load(graph, vectors)
            self.graph = graph
            self.synced_at, self.synced_wall = self.clock(), time.time()
        return self.summary(refresh=False)

    def _fresh(self) -> Graph:
        if self.synced_at is None or self.clock() - self.synced_at > self.ttl:
            self.sync()
        return self.graph

    def summary(self, refresh: bool = True) -> dict[str, Any]:
        graph = self._fresh() if refresh else self.graph
        kinds: dict[str, int] = {}
        for node in graph.nodes.values():
            kinds[node.kind] = kinds.get(node.kind, 0) + 1
        return {
            "backend": self.store.backend,
            "note": self.note or None,
            "semanticSearch": f"vector index ({self.embedder.model})" if self.embedder else "full-text index",
            "syncedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.synced_wall)) if self.synced_wall else None,
            "nodes": kinds,
            "relations": len(graph.edges),
            "features": [{"name": n.name, "title": n.title, "description": n.description}
                         for n in graph.nodes.values() if n.kind == "Feature"],
        }

    # --- Questions --------------------------------------------------------------------------

    def resolve(self, name: str) -> Node:
        """A node by name, title or ref: shop-orders, component:shop-orders, Comprar."""
        graph = self._fresh()
        text = str(name or "").strip()
        if not text:
            raise UnknownNode("Say which component, feature or resource.")
        if text in graph.nodes:
            return graph.nodes[text]
        lowered = text.lower()
        found = [n for n in graph.nodes.values() if lowered in (n.name.lower(), n.title.lower())]
        if not found:
            close = [r for r, _ in self.store.search(text, 5)]
            hint = f" Did you mean: {', '.join(graph.nodes[r].name for r in close)}?" if close else ""
            raise UnknownNode(f"There is nothing called '{text}' in the catalog.{hint}")
        order = {"Feature": 0, "Component": 1, "Resource": 2, "API": 3, "System": 4, "Group": 5}
        return sorted(found, key=lambda n: order.get(n.kind, 9))[0]

    def impact(self, name: str) -> dict[str, Any]:
        node = self.resolve(name)
        return analysis.impact(self.graph, self.store.paths_to(node.ref), node.ref)

    def needs(self, name: str) -> dict[str, Any]:
        node = self.resolve(name)
        return {"target": node.summary(),
                "needs": analysis.needs(self.graph, self.store.paths_from(node.ref), node.ref)}

    def describe(self, name: str) -> dict[str, Any]:
        """A piece with its direct relations, both ways."""
        node = self.resolve(name)
        graph = self.graph

        def side(edges, other):
            return [{"name": graph.nodes[getattr(e, other)].name, "kind": graph.nodes[getattr(e, other)].kind,
                     "relation": e.kind, "mode": e.mode} for e in edges]

        return {**node.summary(), "needs": side(graph.out(node.ref), "target"),
                "neededBy": side(graph.into(node.ref), "source")}

    def diagnose(self, name: str, live: LiveState | None = None) -> dict[str, Any]:
        node = self.resolve(name)
        candidates = analysis.needs(self.graph, self.store.paths_from(node.ref), node.ref)
        if node.kind in ("Component", "Resource"):
            candidates.insert(0, {**node.summary(), "ifItFails": "down", "path": [node.name]})
        pieces = [self.graph.nodes[c["ref"]] for c in candidates]
        states = live(pieces) if live else {}
        sync_needs = {
            piece.ref: {h.ref for h in analysis.worst(self.store.paths_from(piece.ref), self.graph, -1).values()
                        if h.severity == "down"}
            for piece in pieces if states.get(piece.ref, {}).get("state") == "down"
        }
        return analysis.diagnose(self.graph, node.ref, candidates, states, sync_needs)

    def search(self, text: str, limit: int = 8) -> dict[str, Any]:
        graph = self._fresh()
        if not words(text):
            return {"query": text, "results": []}
        scores: dict[str, float] = {}
        method = "full-text"
        if self.embedder:
            try:
                vector = self.embedder.embed([text], query=True)[0]
                for rank, (ref, _) in enumerate(self.store.nearest(vector, limit)):
                    scores[ref] = scores.get(ref, 0) + 1 / (1 + rank)
                method = "vector + full-text"
            except Exception as err:  # noqa: BLE001
                log.warning("Vector search failed: %s", err)
        for rank, (ref, _) in enumerate(self.store.search(text, limit)):
            scores[ref] = scores.get(ref, 0) + 1 / (1 + rank)
        ordered = sorted((r for r in scores if r in graph.nodes and graph.nodes[r].kind not in ("Group", "System")),
                         key=lambda r: -scores[r])[:limit]
        return {"query": text, "method": method,
                "results": [{**graph.nodes[r].summary(), "score": round(scores[r], 3)} for r in ordered]}
