"""The relation graph, built from the software catalog.

Every repository describes itself in its catalog-info.yaml (the same files
the portal reads): what it is, who owns it, what it depends on, the APIs it
provides and consumes. This module turns those entities into one graph of
"needs" relations, so the platform can answer questions that cross
repositories: what breaks if X fails, what X needs, what could be failing
when a business feature gives errors.

Nodes (one per catalog entity, `ref` is "<kind>:<name>"):

    Component   services and websites (spec.type service, website, ...)
    Feature     a business feature: a Component with spec.type feature
                (Comprar, Seguir mi envío...); its dependsOn is its path
    API         a REST API (openapi, grpc, graphql) or an event (asyncapi)
    Resource    databases, message brokers...
    Group       the owner teams
    System      what the components are part of

Edges always go from what needs to what is needed, `NEEDS {kind, mode}`:

    kind          from -> to                    mode
    realized-by   feature -> component          sync
    calls         component -> API              sync   (consumesApis of a REST API, or dependsOn a component)
    provided-by   API -> component              sync
    uses          component -> resource         sync   (dependsOn a resource)
    consumes      component -> event            async  (consumesApis of an asyncapi API)
    published-by  event -> component            async  (providesApis of an asyncapi API)
    carried-by    event -> broker               sync   (annotation platform.starterkit.dev/message-broker on the event)
    publishes-to  component -> broker           buffered with an outbox (annotation
                                                platform.starterkit.dev/publishing: outbox), else sync

A calls, uses or realized-by edge is `optional` instead of `sync` when the
dependent names its target in the annotation
platform.starterkit.dev/optional-dependencies (comma-separated refs, such as
api:default/shop-shipments-api): it has a fallback and keeps answering, with
less, when that piece fails.

`sync` means the dependent fails when what it needs fails; `async` means it
keeps answering but stops getting new events; `buffered` means it keeps
working and its events wait until the broker is back; `optional` means it
keeps answering without what that piece gives it. analysis.py turns
paths of these edges into answers.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Iterable

PREFIX = "platform.starterkit.dev"
EVENT_TYPES = {"asyncapi"}
KINDS = ("Component", "Feature", "API", "Resource", "Group", "System")


@dataclass
class Node:
    ref: str
    kind: str
    name: str
    title: str = ""
    type: str = ""
    description: str = ""
    owner: str = ""
    system: str = ""
    lifecycle: str = ""
    tags: list[str] = field(default_factory=list)
    repository: str = ""
    environment: str = ""
    workload: str = ""
    runbook: str = ""
    features: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        """What an answer shows of a node."""
        data = {k: v for k, v in asdict(self).items() if v not in ("", [], None)}
        data.pop("ref", None)
        return {"ref": self.ref, **data}

    def text(self) -> str:
        """What its meaning is searched on: name, description, tags, team and features."""
        return " ".join(filter(None, [self.name, self.title, self.type, self.description, " ".join(self.tags),
                                      self.owner, self.system, " ".join(self.features)]))


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    kind: str
    mode: str


@dataclass
class Graph:
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)

    def add_edge(self, source: str, target: str, kind: str, mode: str) -> None:
        if source == target or source not in self.nodes or target not in self.nodes:
            return
        edge = Edge(source, target, kind, mode)
        if edge not in self.edges:
            self.edges.append(edge)

    def out(self, ref: str) -> list[Edge]:
        return [e for e in self.edges if e.source == ref]

    def into(self, ref: str) -> list[Edge]:
        return [e for e in self.edges if e.target == ref]


def ref(text: Any, default_kind: str) -> str | None:
    """A catalog reference as "<kind>:<name>": component:default/x, resource:x or x."""
    if not isinstance(text, str) or not text.strip():
        return None
    text = text.strip()
    kind, _, rest = text.partition(":") if ":" in text else (default_kind, "", text)
    name = rest.split("/")[-1]
    return f"{kind.lower()}:{name}" if name else None


def _kind_of(document: dict[str, Any]) -> str | None:
    kind = document.get("kind")
    spec = document.get("spec") or {}
    if kind == "Component" and spec.get("type") == "feature":
        return "Feature"
    return kind if kind in KINDS else None


def _node_ref(kind: str, name: str) -> str:
    # A feature is still a Component in the catalog: same reference space.
    return f"{'component' if kind == 'Feature' else kind.lower()}:{name}"


def build(documents: Iterable[dict[str, Any]]) -> Graph:
    """The relation graph of a set of catalog entities (as catalog_documents returns them)."""
    graph = Graph()
    entities: list[tuple[str, dict[str, Any]]] = []
    for document in documents:
        if not isinstance(document, dict):
            continue
        kind = _kind_of(document)
        meta, spec = document.get("metadata") or {}, document.get("spec") or {}
        name = meta.get("name")
        if not kind or not isinstance(name, str) or not name:
            continue
        annotations = meta.get("annotations") or {}
        links = meta.get("links") or []
        runbook = annotations.get(f"{PREFIX}/runbook") or next(
            (link.get("url", "") for link in links if isinstance(link, dict)
             and "runbook" in str(link.get("title", "")).lower()), "")
        node = Node(
            ref=_node_ref(kind, name), kind=kind, name=name, title=str(meta.get("title") or ""),
            type=str(spec.get("type") or ""), description=" ".join(str(meta.get("description") or "").split()),
            owner=(ref(spec.get("owner"), "group") or "").split(":")[-1] if kind != "Group" else "",
            system=(ref(spec.get("system"), "system") or "").split(":")[-1],
            lifecycle=str(spec.get("lifecycle") or ""),
            tags=[str(t) for t in meta.get("tags") or []], repository=str(document.get("repository") or ""),
            environment=str(annotations.get(f"{PREFIX}/environment") or ""),
            workload=str(annotations.get(f"{PREFIX}/workload") or (name if kind in ("Component", "Resource") else "")),
            runbook=str(runbook),
        )
        graph.nodes.setdefault(node.ref, node)
        entities.append((node.ref, document))

    # Teams and systems that are only referenced still get a node (who to call).
    for node in list(graph.nodes.values()):
        if node.owner and f"group:{node.owner}" not in graph.nodes:
            graph.nodes[f"group:{node.owner}"] = Node(ref=f"group:{node.owner}", kind="Group", name=node.owner)
        if node.system and f"system:{node.system}" not in graph.nodes:
            graph.nodes[f"system:{node.system}"] = Node(ref=f"system:{node.system}", kind="System", name=node.system)

    def api(reference: Any) -> Node | None:
        target = ref(reference, "api")
        if not target:
            return None
        if target not in graph.nodes:  # consumed or provided, but never described
            graph.nodes[target] = Node(ref=target, kind="API", name=target.split(":", 1)[1])
        return graph.nodes[target]

    # Each event's broker: an annotation of the event (API) itself.
    for source, document in entities:
        node = graph.nodes[source]
        annotations = (document.get("metadata") or {}).get("annotations") or {}
        broker = ref(annotations.get(f"{PREFIX}/message-broker"), "resource")
        if node.kind == "API" and broker:
            if broker not in graph.nodes:
                graph.nodes[broker] = Node(ref=broker, kind="Resource", name=broker.split(":", 1)[1],
                                           type="message-broker", workload=broker.split(":", 1)[1])
            graph.add_edge(source, broker, "carried-by", "sync")

    for source, document in entities:
        node = graph.nodes[source]
        spec = document.get("spec") or {}
        annotations = (document.get("metadata") or {}).get("annotations") or {}
        outbox = str(annotations.get(f"{PREFIX}/publishing") or "").lower() == "outbox"
        optional = {ref(r.strip(), "component") for r in
                    str(annotations.get(f"{PREFIX}/optional-dependencies") or "").split(",") if r.strip()}

        def needed(target: str) -> str:
            return "optional" if target in optional else "sync"

        for dependency in spec.get("dependsOn") or []:
            target = ref(dependency, "component")
            if not target or target not in graph.nodes:
                continue
            target_kind = graph.nodes[target].kind
            if node.kind == "Feature":
                graph.add_edge(source, target, "realized-by" if target_kind in ("Component", "Feature") else "uses",
                               needed(target))
            elif target_kind in ("Component", "Feature"):
                graph.add_edge(source, target, "calls", needed(target))
            elif target_kind == "Resource":
                graph.add_edge(source, target, "uses", needed(target))
        for provided in spec.get("providesApis") or []:
            found = api(provided)
            if not found:
                continue
            is_event = graph.nodes[found.ref].type in EVENT_TYPES
            graph.add_edge(found.ref, source, "published-by" if is_event else "provided-by",
                           "async" if is_event else "sync")
            if is_event:
                for broker in graph.out(found.ref):
                    if broker.kind == "carried-by":
                        graph.add_edge(source, broker.target, "publishes-to", "buffered" if outbox else "sync")
        for consumed in spec.get("consumesApis") or []:
            found = api(consumed)
            if not found:
                continue
            is_event = found.type in EVENT_TYPES
            graph.add_edge(source, found.ref, "consumes" if is_event else "calls",
                           "async" if is_event else needed(found.ref))
    return graph
