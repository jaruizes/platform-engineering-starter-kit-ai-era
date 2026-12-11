# Relation graph

The cognitive layer's map of how everything is related: business features,
services, APIs, events, databases, message brokers, systems and teams. It is
built from the software catalog (the `catalog-info.yaml` of every repository
in the Git server, the same files the portal reads) and kept in
[FalkorDB](https://www.falkordb.com/), a graph database queried with Cypher.

It answers three questions that cross repositories:

| Question | API | platformctl | MCP tool | Portal |
|---|---|---|---|---|
| What breaks if X fails, and who owns it? | `GET /v1/relation-graph/impact?name=` | `impact <name>` | `what_breaks_if` | Card "What breaks if this fails" |
| What does X need? | `GET /v1/relation-graph/needs?name=` | `needs <name>` | `what_it_needs` | Card "What this feature needs" |
| X gives errors: what could be failing? | `GET /v1/relation-graph/diagnosis?name=&environment=` | `diagnose <name>` | `diagnose` | |
| Which pieces are about...? | `GET /v1/relation-graph/search?q=` | `find <text>` | `search_catalog` | |

The platform assistant (`platformctl ask`) has the same tools. Only the
platform API reads and writes the graph: every channel goes through it, with
the caller's identity (the diagnosis only reads the live state of the
environments the caller can see).

## Model

Nodes are catalog entities; edges go from what needs to what is needed:

| Edge | From → to | Mode | Declared with |
|---|---|---|---|
| realized-by | feature → component | sync | `dependsOn` of a Component with `spec.type: feature` |
| calls | component → API | sync | `consumesApis` of a REST API (or `dependsOn` a component) |
| provided-by | API → component | sync | `providesApis` |
| uses | component → resource | sync | `dependsOn` a Resource (a database) |
| consumes | component → event | async | `consumesApis` of an `asyncapi` API |
| published-by | event → component | async | `providesApis` of an `asyncapi` API |
| carried-by | event → broker | sync | annotation `platform.starterkit.dev/message-broker` on the event |
| publishes-to | component → broker | buffered with an outbox, else sync | annotation `platform.starterkit.dev/publishing: outbox` |

A `calls`, `uses` or `realized-by` edge is `optional` when the dependent lists
its target in `platform.starterkit.dev/optional-dependencies`: it has a
fallback. When a piece fails, each piece that needs it is **down** (every edge
on the way is sync), **degraded** (an async or optional edge: it keeps
answering, with no new events or with its fallback) or **buffered** (its
events wait in its outbox). Degradation does not travel up through calls, and
a feature's path is the one it declares
([`relation_graph/analysis.py`](relation_graph/analysis.py) has the rules).

The diagnosis adds the live state: for every piece a feature needs, its pods
in its environment (annotations `platform.starterkit.dev/environment` and
`platform.starterkit.dev/workload`). A piece that is down and needs nothing
that is down is the likely cause; the rest are consequences.

Search uses FalkorDB's full-text index (name, title, description, tags) and,
when the platform has an embeddings model (`EMBEDDINGS_API_KEY`), a vector
index for search by meaning.

## Running it

- [`deploy/falkordb.yaml`](deploy/falkordb.yaml): FalkorDB in
  `platform-system`, installed by `make up`. Only the platform
  API reaches it. The graph is rebuilt from the catalog every minute
  (`RELATION_GRAPH_TTL`) or on demand (`platformctl graph --sync`), so it needs
  no storage of its own.
- Without `FALKORDB_URL` (or if FalkorDB is down) the API keeps answering
  from an in-memory graph, and `platformctl graph` says so.
- `make graph-ui` opens FalkorDB's browser on http://localhost:3001 (connect
  to `localhost:6379`, graph `platform`).

## Tests

```bash
python3 -m pytest -q platform/cognitive/relation-graph/tests        # in memory (part of make test)
docker run -d -p 6379:6379 falkordb/falkordb:v4.14.6
FALKORDB_URL=redis://localhost:6379 python3 -m pytest -q platform/cognitive/relation-graph/tests
```

The tests use the demo shop ([`demo/shop`](../../../demo/shop)), and both
stores must give the same answers. The demo is in
[`demo/episodes/11-que-se-cae-si-falla.md`](../../../demo/episodes/11-que-se-cae-si-falla.md).
