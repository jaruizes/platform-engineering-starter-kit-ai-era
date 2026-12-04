"""Where the relation graph lives and how it is traversed.

FalkorStore keeps it in FalkorDB (a graph database, Cypher over Redis): the
platform asks it for the paths between pieces, searches it by text (full-text
index) and by meaning (vector index, when there is an embeddings model), and
people can explore it in the FalkorDB browser. MemoryStore does the same in
the process, for tests and when FalkorDB is not reachable.

Both answer the same primitive: the paths of NEEDS edges that end (or start)
at a node, as (node refs, edge kinds, edge modes). What those paths mean is
decided in analysis.py, once, for both.
"""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlparse

from .model import Graph

MAX_DEPTH = 8
MAX_PATHS = 5000


@dataclass(frozen=True)
class Path:
    refs: tuple[str, ...]       # refs[0] needs ... needs refs[-1]
    kinds: tuple[str, ...]      # kinds[i] is the edge refs[i] -> refs[i + 1]
    modes: tuple[str, ...]


class Store(Protocol):
    backend: str

    def load(self, graph: Graph, embeddings: dict[str, list[float]] | None = None) -> None: ...

    def paths_to(self, ref: str) -> list[Path]: ...

    def paths_from(self, ref: str) -> list[Path]: ...

    def search(self, text: str, limit: int = 8) -> list[tuple[str, float]]: ...

    def nearest(self, vector: list[float], limit: int = 8) -> list[tuple[str, float]]: ...


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[\wáéíóúüñ]+", text.lower()) if len(w) > 2]


def _stem(word: str) -> str:
    # Good enough for Spanish and English plurals: envíos/envío, orders/order.
    for suffix in ("es", "s"):
        if word.endswith(suffix) and len(word) > len(suffix) + 3:
            return word[: -len(suffix)]
    return word


class MemoryStore:
    backend = "memory"

    def __init__(self) -> None:
        self.graph = Graph()
        self.vectors: dict[str, list[float]] = {}

    def load(self, graph: Graph, embeddings: dict[str, list[float]] | None = None) -> None:
        self.graph = graph
        self.vectors = dict(embeddings or {})

    def _walk(self, start: str, forward: bool) -> list[Path]:
        found: list[Path] = []
        stack: list[tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = [((start,), (), ())]
        while stack and len(found) < MAX_PATHS:
            refs, kinds, modes = stack.pop()
            if len(kinds) >= MAX_DEPTH:
                continue
            here = refs[-1]
            for edge in (self.graph.out(here) if forward else self.graph.into(here)):
                nxt = edge.target if forward else edge.source
                if nxt in refs:
                    continue
                path = (refs + (nxt,), kinds + (edge.kind,), modes + (edge.mode,))
                found.append(Path(*path) if forward else Path(tuple(reversed(path[0])), tuple(reversed(path[1])),
                                                              tuple(reversed(path[2]))))
                stack.append(path)
        return found

    def paths_to(self, ref: str) -> list[Path]:
        return self._walk(ref, forward=False)

    def paths_from(self, ref: str) -> list[Path]:
        return self._walk(ref, forward=True)

    def search(self, text: str, limit: int = 8) -> list[tuple[str, float]]:
        query = {_stem(w) for w in words(text)}
        texts = {ref: [_stem(w) for w in words(node.text())] for ref, node in self.graph.nodes.items()}
        # Rare words weigh more (idf): "stock" says more than "shop".
        idf = {w: math.log(1 + len(texts) / (1 + sum(1 for t in texts.values() if w in t))) for w in query}
        scored = []
        for node in self.graph.nodes.values():
            mine = texts[node.ref]
            named = {_stem(x) for x in words(f"{node.name} {node.title} {' '.join(node.tags)}")}
            score = sum(idf[w] * (2 if w in named else 1) for w in query if w in mine)
            if score:
                scored.append((node.ref, round(score, 2)))
        return sorted(scored, key=lambda s: -s[1])[:limit]

    def nearest(self, vector: list[float], limit: int = 8) -> list[tuple[str, float]]:
        def cosine(a: list[float], b: list[float]) -> float:
            na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
            return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0

        scored = [(ref, round(cosine(vector, v), 4)) for ref, v in self.vectors.items()]
        return sorted(scored, key=lambda s: -s[1])[:limit]


class FalkorStore:
    """The graph in FalkorDB. Every node has the label Node plus its kind (Component, Feature, API...)."""

    backend = "falkordb"

    def __init__(self, url: str, name: str = "platform") -> None:
        from falkordb import FalkorDB

        parsed = urlparse(url)
        self.db = FalkorDB(host=parsed.hostname or "localhost", port=parsed.port or 6379,
                           password=parsed.password or None, socket_timeout=10)
        self.name = name
        self.graph = self.db.select_graph(name)

    def _query(self, cypher: str, params: dict[str, Any] | None = None) -> list[list[Any]]:
        return self.graph.query(cypher, params or {}).result_set

    def load(self, graph: Graph, embeddings: dict[str, list[float]] | None = None) -> None:
        try:
            self.graph.delete()
        except Exception:  # noqa: BLE001 - there was no graph yet
            pass
        self.graph = self.db.select_graph(self.name)
        self._query("CREATE INDEX FOR (n:Node) ON (n.ref)")
        for kind in sorted({n.kind for n in graph.nodes.values()}):
            rows = [{**{k: v for k, v in n.summary().items() if not isinstance(v, list)},
                     "tags": n.tags, "features": n.features, "text": n.text(),
                     "keywords": " ".join([n.name.replace("-", " "), n.title, *n.tags])}
                    for n in graph.nodes.values() if n.kind == kind]
            # kind is one of model.KINDS: safe as a label.
            self._query(f"UNWIND $rows AS row CREATE (n:Node:{kind}) SET n = row", {"rows": rows})
        rows = [{"s": e.source, "t": e.target, "kind": e.kind, "mode": e.mode} for e in graph.edges]
        self._query("UNWIND $rows AS e MATCH (a:Node {ref: e.s}), (b:Node {ref: e.t}) "
                    "CREATE (a)-[:NEEDS {kind: e.kind, mode: e.mode}]->(b)", {"rows": rows})
        # Ownership and systems too, so the graph can be explored whole in the FalkorDB browser.
        owned = [{"s": n.ref, "t": f"group:{n.owner}"} for n in graph.nodes.values() if n.owner]
        self._query("UNWIND $rows AS e MATCH (a:Node {ref: e.s}), (b:Node {ref: e.t}) CREATE (a)-[:OWNED_BY]->(b)",
                    {"rows": owned})
        parts = [{"s": n.ref, "t": f"system:{n.system}"} for n in graph.nodes.values() if n.system]
        self._query("UNWIND $rows AS e MATCH (a:Node {ref: e.s}), (b:Node {ref: e.t}) CREATE (a)-[:PART_OF]->(b)",
                    {"rows": parts})
        # What a piece is called and tagged with weighs more than what its description mentions.
        self._query("CALL db.idx.fulltext.createNodeIndex('Node', {field: 'keywords', weight: 3}, "
                    "{field: 'title', weight: 2}, 'text')")
        if embeddings:
            dimension = len(next(iter(embeddings.values())))
            self._query(f"CREATE VECTOR INDEX FOR (n:Node) ON (n.embedding) OPTIONS "
                        f"{{dimension: {int(dimension)}, similarityFunction: 'cosine'}}")
            self._query("UNWIND $rows AS row MATCH (n:Node {ref: row.ref}) SET n.embedding = vecf32(row.v)",
                        {"rows": [{"ref": r, "v": v} for r, v in embeddings.items()]})
        # Indexes are built in the background: answer only once they are ready.
        for _ in range(50):
            if all(row[7] == "OPERATIONAL" for row in self._query("CALL db.indexes()")):
                break
            time.sleep(0.1)

    def _paths(self, cypher: str, ref: str) -> list[Path]:
        rows = self._query(cypher + " RETURN [m IN nodes(p) | m.ref], [r IN relationships(p) | r.kind], "
                                    f"[r IN relationships(p) | r.mode] LIMIT {MAX_PATHS}", {"ref": ref})
        # Variable-length paths never repeat an edge, but may repeat a node in a cycle.
        return [Path(tuple(refs), tuple(kinds), tuple(modes)) for refs, kinds, modes in rows
                if len(set(refs)) == len(refs)]

    def paths_to(self, ref: str) -> list[Path]:
        return self._paths(f"MATCH p = (:Node)-[:NEEDS*1..{MAX_DEPTH}]->(:Node {{ref: $ref}})", ref)

    def paths_from(self, ref: str) -> list[Path]:
        return self._paths(f"MATCH p = (:Node {{ref: $ref}})-[:NEEDS*1..{MAX_DEPTH}]->(:Node)", ref)

    def search(self, text: str, limit: int = 8) -> list[tuple[str, float]]:
        terms = [_stem(w) for w in words(text)]
        if not terms:
            return []
        # RediSearch syntax: any of the words, with prefixes (envío matches envíos).
        query = "|".join(f"{t}*" for t in sorted(set(terms)))
        rows = self._query("CALL db.idx.fulltext.queryNodes('Node', $q) YIELD node, score "
                           f"RETURN node.ref, score ORDER BY score DESC LIMIT {int(limit)}", {"q": query})
        return [(r, round(float(s), 2)) for r, s in rows]

    def nearest(self, vector: list[float], limit: int = 8) -> list[tuple[str, float]]:
        try:
            rows = self._query(f"CALL db.idx.vector.queryNodes('Node', 'embedding', {int(limit)}, vecf32($v)) "
                               "YIELD node, score RETURN node.ref, score", {"v": vector})
        except Exception:  # noqa: BLE001 - no vector index (no embeddings model)
            return []
        # FalkorDB answers a distance (lower is closer): as a score, higher is closer.
        return [(r, round(1 / (1 + float(s)), 4)) for r, s in rows]
