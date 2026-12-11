"""Platform agents: work an agent does for a team (document an API, upgrade
versions, review a pull request), offered like any other capability.

Each agent is defined in platform/capabilities/agents/<name>/agent.yaml. The
platform API checks the request and who asks for it, then runs one
Kubernetes Job per task in the platform-agents namespace, with the agent's
own Git server account and no Kubernetes permissions. The Job writes its
result (a pull request or a review) in its termination message.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .golden_paths import InvalidRequest
from .identity import PREFIX, Identity

NAMESPACE = os.environ.get("AGENTS_NAMESPACE", "platform-agents")
IMAGE = os.environ.get("AGENT_IMAGE", "platform-starter-kit/platform-agent:dev")
TASK_LABEL = f"{PREFIX}/agent-task"
REPOSITORY = re.compile(r"^[A-Za-z0-9][-A-Za-z0-9._]{0,99}$")
MAX_REPOSITORIES = 10
# Where agents with target "platform" open their pull request.
PLATFORM_REPOSITORY = os.environ.get("PLATFORM_REPOSITORY", "platform-starter-kit")
DEFAULT_DIR = Path(__file__).resolve().parents[2] / "agents"


def agents_dir() -> Path:
    return Path(os.environ.get("AGENTS_DIR", DEFAULT_DIR))


@dataclass(frozen=True)
class PlatformAgent:
    name: str
    title: str
    description: str
    output: str
    stage: str
    parameters: dict[str, dict[str, Any]]
    guardrails: tuple[dict[str, str], ...]
    cost_note: str = ""
    # Where it works: "repository" (the repository it is asked for) or
    # "platform" (a pull request in the platform repository, reading others).
    target: str = "repository"

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name, "kind": "PlatformAgent", "title": self.title, "description": self.description,
            "output": self.output, "stage": self.stage, "costNote": self.cost_note, "target": self.target,
            "parameters": {k: {key: v[key] for key in ("description", "required", "type", "default", "enum") if key in v}
                           for k, v in self.parameters.items()},
            "guardrails": [f"{g['id']}: {g['rule']}" for g in self.guardrails],
            "howToRequest": f"run_platform_agent(agent='{self.name}', parameters={{...}}), or "
                            f"POST /v1/agents/{self.name}/tasks",
        }

    def check(self, given: dict[str, Any]) -> dict[str, Any]:
        """The task's parameters: known, required ones present, the right type."""
        if not isinstance(given, dict):
            raise InvalidRequest("parameters must be an object.")
        unknown = sorted(set(given) - set(self.parameters))
        if unknown:
            raise InvalidRequest(f"The {self.title} has no parameter {', '.join(unknown)}.")
        values: dict[str, Any] = {}
        for key, spec in self.parameters.items():
            value = given.get(key)
            if value in (None, ""):
                if spec.get("required"):
                    raise InvalidRequest(f"{key} is required: {spec.get('description', '')}")
                continue
            kind = spec.get("type", "string")
            if kind == "integer":
                try:
                    value = int(value)
                except (TypeError, ValueError) as err:
                    raise InvalidRequest(f"{key} must be a number.") from err
                if value < 1:
                    raise InvalidRequest(f"{key} must be a positive number.")
            else:
                value = str(value).strip()
                if kind == "repositories":
                    names = [n.rstrip("/").split("/")[-1].removesuffix(".git")
                             for n in re.split(r"[,\s]+", value) if n]
                    if not names or len(names) > MAX_REPOSITORIES:
                        raise InvalidRequest(f"{key} must name between 1 and {MAX_REPOSITORIES} repositories, "
                                             "separated by commas.")
                    if bad := [n for n in names if not REPOSITORY.match(n)]:
                        raise InvalidRequest(f"{key}: {', '.join(bad)} is not the name of a repository.")
                    value = ",".join(dict.fromkeys(names))
                elif kind == "repository":
                    value = value.rstrip("/").split("/")[-1].removesuffix(".git")
                    if not REPOSITORY.match(value):
                        raise InvalidRequest(f"{key} must be the name of a repository, for example orders-service.")
                elif len(value) > 2000:
                    raise InvalidRequest(f"{key} is too long (2000 characters at most).")
                if spec.get("enum"):
                    value = value.upper() if value.upper() in spec["enum"] else value
                    if value not in spec["enum"]:
                        raise InvalidRequest(f"{key} must be one of {', '.join(spec['enum'])}.")
            values[key] = value
        return values


def load(directory: Path) -> PlatformAgent:
    document = yaml.safe_load((directory / "agent.yaml").read_text())
    meta, spec = document["metadata"], document["spec"]
    return PlatformAgent(
        name=meta["name"], title=meta.get("title", meta["name"]),
        description=" ".join(str(meta.get("description", "")).split()),
        output=spec["output"], stage=spec.get("stage", "experimental"),
        parameters=spec.get("parameters") or {}, guardrails=tuple(spec.get("guardrails") or ()),
        cost_note=spec.get("costNote", ""), target=spec.get("target", "repository"),
    )


def catalog(directory: Path | None = None) -> dict[str, PlatformAgent]:
    base = directory or agents_dir()
    return {a.name: a for a in (load(f.parent) for f in sorted(base.glob("*/agent.yaml")))}


# Following a task: whoever started it gets a token that reads only that task,
# for an hour. The portal's form waits for the pull request with it, because
# the person's own access token expires in a few minutes.
FOLLOW_SECRET = (os.environ.get("AGENT_FOLLOW_SECRET") or secrets.token_hex(32)).encode()
FOLLOW_SECONDS = 3600


def follow_token(task: str, now: float | None = None) -> str:
    expires = int(now if now is not None else time.time()) + FOLLOW_SECONDS
    signature = hmac.new(FOLLOW_SECRET, f"{task}:{expires}".encode(), hashlib.sha256).hexdigest()
    return f"{expires}.{signature}"


def can_follow(task: str, token: str, now: float | None = None) -> bool:
    expires, _, signature = str(token or "").partition(".")
    if not expires.isdigit() or int(expires) < (now if now is not None else time.time()):
        return False
    expected = hmac.new(FOLLOW_SECRET, f"{task}:{expires}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def new_task_id() -> str:
    return secrets.token_hex(4)


def job_manifest(agent: PlatformAgent, task_id: str, values: dict[str, Any], team: str | None,
                 identity: Identity, image: str = IMAGE) -> dict[str, Any]:
    """One task of an agent: a Job with the agent's Git account and the model access, nothing else."""
    name = f"{agent.name}-{task_id}"
    annotations = {
        **identity.annotations(),
        f"{PREFIX}/requested-by": identity.requester,
        f"{PREFIX}/repository": str(values.get("repository") or PLATFORM_REPOSITORY),
        f"{PREFIX}/parameters": json.dumps(values),
    }
    labels = {TASK_LABEL: "true", f"{PREFIX}/agent": agent.name, f"{PREFIX}/team": team or "platform-team",
              "app.kubernetes.io/name": "platform-agent"}
    git_secret = f"agent-{agent.name}-git"
    env = [
        {"name": "AGENT_NAME", "value": agent.name},
        {"name": "AGENT_TASK_ID", "value": task_id},
        {"name": "AGENT_PARAMETERS", "value": json.dumps(values)},
        {"name": "AGENT_REQUESTED_BY", "value": identity.display},
        {"name": "GIT_API_URL", "value": os.environ.get("GIT_API_URL", "http://gitea.platform-system.svc:3000")},
        {"name": "GIT_URL", "value": os.environ.get("GIT_URL", "http://localhost:3000")},
        {"name": "GIT_OWNER", "value": os.environ.get("GIT_OWNER", "platform")},
        {"name": "PLATFORM_REPOSITORY", "value": PLATFORM_REPOSITORY},
        {"name": "GIT_USERNAME", "valueFrom": {"secretKeyRef": {"name": git_secret, "key": "username"}}},
        {"name": "GIT_PASSWORD", "valueFrom": {"secretKeyRef": {"name": git_secret, "key": "password"}}},
    ]
    return {
        "apiVersion": "batch/v1", "kind": "Job",
        "metadata": {"name": name, "namespace": NAMESPACE, "labels": labels, "annotations": annotations},
        "spec": {
            "backoffLimit": 0,
            "activeDeadlineSeconds": int(os.environ.get("AGENT_TASK_TIMEOUT_SECONDS", "1800")),
            "ttlSecondsAfterFinished": 7 * 24 * 3600,
            "template": {
                "metadata": {"labels": labels},
                "spec": {
                    "restartPolicy": "Never",
                    # No Kubernetes API access: the agent only reaches the Git server and the model.
                    "serviceAccountName": "platform-agent",
                    "automountServiceAccountToken": False,
                    "securityContext": {"runAsNonRoot": True, "seccompProfile": {"type": "RuntimeDefault"}},
                    "containers": [{
                        "name": "agent", "image": image,
                        "imagePullPolicy": os.environ.get("AGENT_IMAGE_PULL_POLICY", "IfNotPresent"),
                        "env": env,
                        # Model access: ANTHROPIC_API_KEY (or MODEL_PROVIDER=bedrock, AWS_REGION, AGENT_MODEL).
                        "envFrom": [{"secretRef": {"name": "platform-agents-model", "optional": True}}],
                        "terminationMessagePolicy": "File",
                        "resources": {"requests": {"cpu": "100m", "memory": "256Mi"},
                                      "limits": {"memory": "1Gi"}},
                        "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                        "volumeMounts": [{"name": "work", "mountPath": "/work"}, {"name": "tmp", "mountPath": "/tmp"}],
                    }],
                    "volumes": [{"name": "work", "emptyDir": {"sizeLimit": "2Gi"}},
                                {"name": "tmp", "emptyDir": {}}],
                },
            },
        },
    }


def summarize(job: dict[str, Any], result: dict[str, Any] | None) -> dict[str, Any]:
    """What people and agents see of a task."""
    meta, status = job.get("metadata", {}), job.get("status", {}) or {}
    annotations, labels = meta.get("annotations") or {}, meta.get("labels") or {}
    if status.get("succeeded"):
        state = "succeeded"
    elif status.get("failed"):
        state = "failed"
    else:
        state = "running"
    if result and result.get("status") == "failed":
        state = "failed"
    try:
        parameters = json.loads(annotations.get(f"{PREFIX}/parameters") or "{}")
    except ValueError:
        parameters = {}
    task = {
        "task": meta.get("name", ""), "agent": labels.get(f"{PREFIX}/agent", ""),
        "team": labels.get(f"{PREFIX}/team"), "repository": annotations.get(f"{PREFIX}/repository", ""),
        "parameters": parameters, "status": state,
        "requestedBy": annotations.get(f"{PREFIX}/requested-by", ""),
        "onBehalfOf": annotations.get(f"{PREFIX}/on-behalf-of"),
        "startedAt": status.get("startTime") or meta.get("creationTimestamp"),
        "finishedAt": status.get("completionTime"),
    }
    if result:
        task["result"] = result
    if state == "failed" and not result:
        task["result"] = {"status": "failed", "error": "The task stopped before it reported a result "
                                                       "(time limit, or the runner could not start)."}
    return task
