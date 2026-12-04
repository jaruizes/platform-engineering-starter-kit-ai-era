"""Platform agent definitions (agent.yaml + instructions.md), read by the
runner. The platform API reads the same files to offer and check requests."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_DIR = Path(__file__).resolve().parents[2]


def agents_dir() -> Path:
    return Path(os.environ.get("AGENTS_DIR", DEFAULT_DIR))


@dataclass(frozen=True)
class AgentDefinition:
    name: str
    title: str
    description: str
    output: str                      # pull-request | review
    parameters: dict[str, dict[str, Any]]
    instructions: str
    write: bool = False
    protected_paths: tuple[str, ...] = ()
    writable_paths: tuple[str, ...] = ()
    max_changed_files: int = 0
    effort: str = "high"
    max_turns: int = 60
    guardrails: tuple[dict[str, str], ...] = field(default_factory=tuple)
    # Evidence the runner adds to the task: "supply-chain" (required) or "supply-chain:optional".
    context: tuple[str, ...] = ()
    # "repository": works on the repository it is asked for. "platform": opens its
    # pull request in the platform repository and reads the repositories it is given.
    target: str = "repository"

    def values(self, given: dict[str, Any]) -> dict[str, Any]:
        """The parameters of a task, with the defaults of the definition."""
        result = {}
        for key, spec in self.parameters.items():
            value = given.get(key)
            if value in (None, ""):
                value = spec.get("default", "")
            result[key] = value
        return result


def load(directory: Path) -> AgentDefinition:
    spec_file = directory / "agent.yaml"
    document = yaml.safe_load(spec_file.read_text())
    if document.get("kind") != "PlatformAgent":
        raise ValueError(f"{spec_file} is not a PlatformAgent.")
    meta, spec = document["metadata"], document["spec"]
    permissions = spec.get("permissions") or {}
    model = spec.get("model") or {}
    return AgentDefinition(
        name=meta["name"],
        title=meta.get("title", meta["name"]),
        description=" ".join(str(meta.get("description", "")).split()),
        output=spec["output"],
        parameters=spec.get("parameters") or {},
        instructions=(directory / "instructions.md").read_text(),
        write=bool(permissions.get("write", False)),
        protected_paths=tuple(permissions.get("protectedPaths") or ()),
        writable_paths=tuple(permissions.get("writablePaths") or ()),
        max_changed_files=int(permissions.get("maxChangedFiles", 0)),
        effort=str(model.get("effort", "high")),
        max_turns=int(model.get("maxTurns", 60)),
        guardrails=tuple(spec.get("guardrails") or ()),
        context=tuple(str(c) for c in spec.get("context") or ()),
        target=str(spec.get("target", "repository")),
    )


def catalog(directory: Path | None = None) -> dict[str, AgentDefinition]:
    base = directory or agents_dir()
    return {d.name: d for d in (load(f.parent) for f in sorted(base.glob("*/agent.yaml")))}
