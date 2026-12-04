"""What the paths of the relation graph mean: impact, needs and diagnosis.

A path is a chain of NEEDS edges (model.py): refs[0] needs refs[1] ... needs
refs[-1]. When refs[-1] fails, refs[0] is affected:

    down       every edge is sync: it stops working (or the part that uses it does)
    degraded   some edge is async: it keeps answering, but gets no new events;
               or optional: it has a fallback and answers with less
    buffered   it publishes to the failed broker through an outbox: it keeps
               working and its events wait until the broker is back

Two rules keep the answers true to how the system behaves:

- A buffered edge stops the failure: only the publisher itself is told (its
  events wait); nothing that needs the publisher is affected through it.
- Degradation does not travel up through calls: a service that calls one
  that gets no new events, or that answers with less, still gets answers,
  so it is not affected.
- A feature lists its path (the components that serve it) explicitly, so
  from a feature the calls between components are not followed: if
  shipments fails, the BFF still serves Comprar. A feature still needs the
  resources of its components and, through the events they consume, the
  publisher of those events and the broker that carries them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .model import Graph
from .store import Path

SEVERITY = {"down": 3, "degraded": 2, "buffered": 1}
DEGRADING = {"async", "optional"}
CALLS = {"calls", "provided-by"}


@dataclass
class Hit:
    ref: str
    severity: str
    path: Path


def severity(path: Path, graph: Graph) -> str | None:
    """How path.refs[0] is affected when path.refs[-1] fails (None: it is not)."""
    if graph.nodes[path.refs[0]].kind == "Feature":
        rest = path.kinds[1:]
        if any(kind in CALLS for kind in rest):
            return None
        if "published-by" in path.kinds[:-1]:  # past the publisher: its own needs are not the feature's
            return None
    if "buffered" in path.modes[1:]:
        return None
    # A caller of something degraded still gets its answers (with no new data): it is not affected.
    for mode in DEGRADING:
        first = next((i for i, m in enumerate(path.modes) if m == mode), None)
        if first is not None and any(kind in CALLS for kind in path.kinds[:first]):
            return None
    if path.modes and path.modes[0] == "buffered":
        return "buffered"
    return "degraded" if DEGRADING & set(path.modes) else "down"


def worst(paths: list[Path], graph: Graph, pick: int) -> dict[str, Hit]:
    """For each node at position `pick` of the paths (0: the dependents, -1: what is needed),
    the worst way it is affected and the shortest path that shows it."""
    found: dict[str, Hit] = {}
    for path in paths:
        level = severity(path, graph)
        if level is None:
            continue
        ref = path.refs[pick]
        current = found.get(ref)
        if (current is None or SEVERITY[level] > SEVERITY[current.severity]
                or (level == current.severity and len(path.refs) < len(current.path.refs))):
            found[ref] = Hit(ref, level, path)
    return found


def chain(path: Path, graph: Graph) -> list[str]:
    return [graph.nodes[r].name for r in path.refs]


WHY = {
    "down": "stops working: it needs {target} synchronously",
    "degraded": "keeps answering, but gets no new events while {target} is down",
    "buffered": "keeps working: its events wait in its outbox until {target} is back",
    "fallback": "keeps answering without what {target} gives it (it has a fallback)",
}


def _entry(graph: Graph, hit: Hit, target: str) -> dict[str, Any]:
    node = graph.nodes[hit.ref]
    return {**node.summary(), "severity": hit.severity, "path": chain(hit.path, graph),
            "why": WHY[_reason(hit)].format(target=graph.nodes[target].name)}


def _reason(hit: Hit) -> str:
    if hit.severity == "degraded" and "async" not in hit.path.modes:
        return "fallback"
    return hit.severity


def impact(graph: Graph, paths_to: list[Path], target: str) -> dict[str, Any]:
    """What breaks if `target` fails, and who owns it."""
    hits = worst(paths_to, graph, 0)
    hits = {ref: hit for ref, hit in hits.items() if graph.nodes[ref].kind in ("Component", "Feature", "Resource")}
    order = sorted(hits.values(), key=lambda h: (-SEVERITY[h.severity], len(h.path.refs), h.ref))
    components = [_entry(graph, h, target) for h in order if graph.nodes[h.ref].kind != "Feature"]
    features = [_entry(graph, h, target) for h in order if graph.nodes[h.ref].kind == "Feature"]
    all_features = sorted(n.name for n in graph.nodes.values() if n.kind == "Feature")
    teams: dict[str, list[str]] = {}
    for entry in components + features:
        if entry.get("owner"):
            teams.setdefault(entry["owner"], []).append(entry["name"])
    node = graph.nodes[target]
    return {
        "target": node.summary(),
        "features": features,
        "unaffectedFeatures": [f for f in all_features if f not in {e["name"] for e in features}
                               and f != node.name],
        "components": components,
        "teams": [{"team": team, "affected": names} for team, names in sorted(teams.items())],
        "summary": {level: sum(1 for e in components + features if e["severity"] == level)
                    for level in ("down", "degraded", "buffered")},
        "note": "down: stops working (sync dependency); degraded: keeps answering but gets no new events "
                "(async, through the message broker) or answers with less (it has a fallback); buffered: keeps "
                "working, its events wait in an outbox.",
    }


def needs(graph: Graph, paths_from: list[Path], source: str) -> list[dict[str, Any]]:
    """What `source` needs, and how it would be affected if each piece failed."""
    hits = worst(paths_from, graph, -1)
    order = sorted((h for h in hits.values() if graph.nodes[h.ref].kind in ("Component", "Resource")),
                   key=lambda h: (-SEVERITY[h.severity], len(h.path.refs), h.ref))
    return [{**graph.nodes[h.ref].summary(), "ifItFails": h.severity, "path": chain(h.path, graph)} for h in order]


def diagnose(graph: Graph, target: str, candidates: list[dict[str, Any]],
             live: dict[str, dict[str, Any]], sync_needs: dict[str, set[str]]) -> dict[str, Any]:
    """Which of the pieces `target` needs is the most likely cause of its errors.

    candidates: needs() of the target (plus the target itself when it is a component).
    live: ref -> {"state": "up" | "down" | "unknown", "detail": ...} from the platform.
    sync_needs: ref -> refs it needs synchronously (to tell a cause from a consequence).
    """
    down = {ref for ref, state in live.items() if state.get("state") == "down"}
    ranked = []
    for candidate in candidates:
        ref = candidate["ref"]
        state = live.get(ref) or {"state": "unknown", "detail": "no live state for it"}
        if state["state"] == "down":
            upstream = sorted(graph.nodes[r].name for r in sync_needs.get(ref, set()) & down)
            verdict = f"consequence of {', '.join(upstream)}" if upstream else "likely cause"
        else:
            verdict = {"up": "working", "unknown": "no live data"}.get(state["state"], state["state"])
        ranked.append({**candidate, "state": state["state"], "detail": state.get("detail", ""), "verdict": verdict})
    rank = {"likely cause": 0, "no live data": 2, "working": 3}
    ranked.sort(key=lambda c: (rank.get(c["verdict"], 1), -SEVERITY.get(c.get("ifItFails", "down"), 3),
                               -len(c.get("path", [])), c["ref"]))
    causes = [c for c in ranked if c["verdict"] == "likely cause"]
    has_live = any(c["state"] != "unknown" for c in ranked)
    if causes:
        names = ", ".join(c["name"] for c in causes)
        conclusion = f"Most likely cause: {names} (down, and nothing it needs is down)."
    elif not has_live:
        conclusion = ("No live state for these pieces: they are the candidates, deepest first. Check them "
                      "in this order.")
    elif any(c["state"] == "down" for c in ranked):
        conclusion = "Several pieces are down; see the consequences."
    else:
        conclusion = ("Every piece it needs is running. Look at its own errors (logs, recent deployments) or at "
                      "data that is not in the graph.")
    return {"target": graph.nodes[target].summary(), "conclusion": conclusion, "candidates": ranked}
