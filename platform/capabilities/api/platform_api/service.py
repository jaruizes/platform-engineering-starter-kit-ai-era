"""The operations of the platform API, independent of any channel.

The HTTP server (server.py) exposes them; the portal, the platform MCP
server and the CLI call them. Each operation receives the identity of the
request (identity.py), is authorized first (authorization.py) and records
who did it, allowed or denied.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from types import ModuleType
from typing import Any, Callable

from . import authorization as authz
from . import agents as platform_agents
from . import golden_paths, proposals
from .authorization import Forbidden
from .git_server import GitServer, GitServerError
from .identity import PREFIX, Identity

Recorder = Callable[..., None]

PLATFORM_REPOSITORY = "platform-starter-kit"
NAME = re.compile(r"^[a-z0-9]([-a-z0-9]{0,28}[a-z0-9])?$")
TASK = re.compile(r"^[a-z0-9][-a-z0-9]{0,62}$")

__all__ = ["Conflict", "Forbidden", "NotFound", "Platform"]


class NotFound(LookupError):
    """There is no such thing (or the requester may not know it exists)."""


class Conflict(Exception):
    """The request is valid, but the thing is not in a state that allows it."""


def _check_name(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not NAME.match(value):
        raise golden_paths.InvalidRequest(
            f"{field_name} must be lowercase letters, numbers and dashes (max 30 characters).")


@dataclass
class Platform:
    git: GitServer
    state: golden_paths.State
    record: Recorder
    catalog: dict[str, golden_paths.CodeGoldenPath]
    cluster: Any = None                 # platform_api.cluster, or a fake in tests
    delivery: Any = None                # platform_api.delivery
    quality: Any = None                 # platform_api.quality
    wait_seconds: float = 60
    sleep: Callable[[float], None] = field(default=time.sleep)
    four_eyes: bool = True              # nobody decides on a request made on their own behalf
    agents: dict[str, platform_agents.PlatformAgent] = field(default_factory=dict)
    relations: Any = None               # relation_graph.RelationGraph (platform/cognitive/relation-graph)

    def _record(self, identity: Identity, action: str, message: str, subject: str, kind: str = "Environment",
                warning: bool = False) -> None:
        self.record(action, message, subject, actor=identity.requester, kind=kind, warning=warning,
                    on_behalf_of=identity.person if identity.is_agent else None)

    def _deny(self, identity: Identity, denied: Forbidden, what: str, subject: str, kind: str = "Environment") -> None:
        self._record(identity, "RequestDenied", f"{identity.display} {what}: {denied}", subject, kind, warning=True)

    def _environment(self, name: str) -> dict[str, Any] | None:
        _check_name(name, "environment")
        return self.cluster.get_environment(name)

    # --- Who am I ---------------------------------------------------------------

    @staticmethod
    def whoami(identity: Identity) -> dict[str, Any]:
        return identity.describe()

    # --- Catalog ----------------------------------------------------------------

    def list_golden_paths(self) -> list[dict[str, Any]]:
        """Code Golden Paths and their parameters (for the CLI and the portal)."""
        return [path.describe() for path in self.catalog.values()]

    def list_offering(self) -> list[dict[str, Any]]:
        """Everything the platform offers: Golden Paths, capabilities and platform agents (for agents)."""
        return self.cluster.GOLDEN_PATHS + self.cluster.list_capabilities() + self.list_agents()

    # --- Environments -----------------------------------------------------------

    def request_environment(self, identity: Identity, team: str, name: str, purpose: str,
                            size: str = "small", ttl_hours: int = 8) -> dict[str, Any]:
        _check_name(team, "team")
        _check_name(name, "name")
        if size not in self.cluster.SIZES:
            raise golden_paths.InvalidRequest("size must be small, medium or large.")
        try:
            ttl_hours = int(ttl_hours)
        except (TypeError, ValueError) as err:
            raise golden_paths.InvalidRequest("ttl_hours must be a number of hours.") from err
        try:
            authz.require_team(identity, team, "request environments")
        except Forbidden as denied:
            self._deny(identity, denied, f"asked for a {size} environment for team {team}", name)
            raise
        manifest = self.cluster.environment_manifest(team, name, purpose, size, ttl_hours, identity.annotations())
        return self._create(identity, manifest, team, f"a {size} environment for team {team}", name, "Environment",
                            accepted=lambda: {
                                "status": "accepted", "environment": name, "namespace": f"env-{name}",
                                "next_step": "Use get_environment to check when it is ready, then deploy_service "
                                             "to deploy into it.",
                            })

    def _create(self, identity: Identity, manifest: dict[str, Any], team: str | None, what: str, subject: str,
                kind: str, accepted: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        """Creates a resource; agent requests outside the guardrails become approval requests."""
        try:
            self.cluster.create_resource(manifest, as_agent=identity.is_agent)
        except self.cluster.Denied as denied:
            if denied.needs_human_approval and identity.is_agent:
                approval_id = self.cluster.create_approval_request(
                    manifest, identity.agent, denied.reason, team=team, on_behalf_of=identity.person)
                self._record(identity, "RequestNeedsApproval", f"{identity.display} asked for {what}: {denied.reason}",
                             subject, kind, warning=True)
                return {
                    "status": "pending_approval",
                    "approval_id": approval_id,
                    "reason": denied.reason,
                    "next_step": (
                        "Tell the user this request needs human approval: an approver of the team, "
                        "other than the user, decides in the developer portal (AI Platform page) or with "
                        f"`platformctl approve {approval_id}`. Use get_approval_status to follow it."
                    ),
                }
            self._record(identity, "RequestDenied", f"{identity.display} asked for {what}: {denied.reason}",
                         subject, kind, warning=True)
            return {"status": "denied", "reason": denied.reason}
        verb = "got" if kind == "Environment" else "requested"
        self._record(identity, "RequestAccepted", f"{identity.display} {verb} {what}", subject, kind)
        return accepted()

    def list_environments(self, identity: Identity, team: str | None = None) -> list[dict[str, Any]]:
        envs = [self.cluster.summarize_environment(e) for e in self.cluster.list_environments()]
        return [e for e in envs if authz.can_read(identity, e["team"]) and (team is None or e["team"] == team)]

    def get_environment(self, identity: Identity, name: str) -> dict[str, Any]:
        env = self._environment(name)
        if env is None:
            raise NotFound(f"There is no environment '{name}'.")
        authz.require_read(identity, authz.team_of_environment(env), f"environment {name}")
        return self.cluster.summarize_environment(env)

    def delete_environment(self, identity: Identity, name: str) -> dict[str, Any]:
        env = self._environment(name)
        if env is None:
            raise NotFound(f"There is no environment '{name}'.")
        annotations = env.get("metadata", {}).get("annotations") or {}
        team = authz.team_of_environment(env)
        try:
            authz.require_delete(identity, team, annotations, f"environment {name}")
        except Forbidden as denied:
            self._deny(identity, denied, f"tried to delete environment {name}", name)
            raise
        deletion = {
            f"{PREFIX}/deleted-by": identity.agent if identity.is_agent else identity.person,
            f"{PREFIX}/deleter-teams": ",".join(identity.teams),
            f"{PREFIX}/deleted-on-behalf-of": identity.person or "",
        }
        try:
            self.cluster.delete_environment(name, deletion, as_agent=identity.is_agent)
        except self.cluster.Denied as denied:
            self._record(identity, "RequestDenied", f"{identity.display} tried to delete environment {name}: "
                         f"{denied.reason}", name, warning=True)
            return {"status": "denied", "name": name, "reason": denied.reason}
        self._record(identity, "EnvironmentDeleted", f"{identity.display} deleted environment {name}", name)
        return {"status": "deleted", "name": name}

    # --- Services ------------------------------------------------------------------

    def _wait_until_ready(self, environment: str) -> dict[str, Any] | None:
        deadline = time.monotonic() + self.wait_seconds
        while True:
            env = self.cluster.get_environment(environment)
            if env is None or self.cluster.summarize_environment(env)["ready"] or time.monotonic() >= deadline:
                return env
            self.sleep(2)

    def deploy_service(self, identity: Identity, environment: str, name: str, image: str | None = None,
                       replicas: int = 1) -> dict[str, Any]:
        _check_name(name, "name")
        env = self._environment(environment)
        if env is None:
            raise NotFound(f"Environment '{environment}' does not exist. Request it first.")
        namespace = f"env-{environment}"
        try:
            authz.require_team(identity, authz.team_of_environment(env), f"deploy into environment {environment}")
        except Forbidden as denied:
            self._deny(identity, denied, f"tried to deploy {name} in {namespace}", environment)
            raise
        env = self._wait_until_ready(environment)
        if env is None or not self.cluster.summarize_environment(env)["ready"]:
            return {"status": "not_ready",
                    "reason": f"Environment '{environment}' is not ready yet. Check it with get_environment."}
        manifest = self.cluster.spring_service_manifest(namespace, name, image, int(replicas), identity.annotations())
        return self._create(identity, manifest, authz.team_of_environment(env), f"{name} in {namespace}",
                            environment, "SpringService",
                            accepted=lambda: {"status": "accepted",
                                              "url": f"http://{name}.{namespace}.svc.cluster.local"})

    def service_status(self, identity: Identity, name: str, environment: str,
                       resource_kind: str = "SpringService") -> dict[str, Any]:
        if resource_kind not in ("SpringService", "App"):
            raise golden_paths.InvalidRequest("resource_kind must be SpringService or App.")
        env = self._environment(environment)
        if env is None:
            raise NotFound(f"There is no environment '{environment}'.")
        authz.require_read(identity, authz.team_of_environment(env), f"environment {environment}")
        return self.delivery.status(name, environment, resource_kind)

    def quality_status(self, identity: Identity, service: str) -> dict[str, Any]:
        owner = self.quality.owner_team(service)
        if owner is None:
            raise NotFound(f"There is no service repository '{service}'.")
        authz.require_read(identity, owner, f"service {service}")
        return self.quality.quality_status(service)

    def supply_chain_status(self, identity: Identity, service: str) -> dict[str, Any]:
        """SBOM and known vulnerabilities of a service's default branch, from its pipeline's evidence."""
        owner = self.quality.owner_team(service)
        if owner is None:
            raise NotFound(f"There is no service repository '{service}'.")
        authz.require_read(identity, owner, f"service {service}")
        return self.quality.supply_chain_status(service)

    def find_component(self, identity: Identity, component: str, version: str | None = None) -> dict[str, Any]:
        """Which services of your teams use a library (name, or group:name), from their SBOMs."""
        component = str(component or "").strip()
        if not re.match(r"^[A-Za-z0-9][-A-Za-z0-9._:]{0,199}$", component):
            raise golden_paths.InvalidRequest("component is a library name, or group:name, for example "
                                              "commons-text or org.apache.commons:commons-text.")
        version = str(version).strip() if version else None
        services, searched, without_evidence = [], 0, []
        for repository in self.quality.service_repositories():
            owner = self.quality.owner_team(repository)
            if owner is None or not authz.can_read(identity, owner):
                continue
            searched += 1
            evidence = self.quality.supply_chain_evidence(repository)
            if evidence is None:
                without_evidence.append(repository)
                continue
            for library in evidence.get("components") or []:
                full = f"{library.get('group', '')}:{library.get('name', '')}"
                if component not in (library.get("name"), full) or (version and library.get("version") != version):
                    continue
                vulnerabilities = sorted({f["id"] for f in evidence.get("findings") or []
                                          if f.get("package") == full and f.get("installed") == library.get("version")})
                services.append({"service": repository, "team": owner, "component": full,
                                 "version": library.get("version"), "purl": library.get("purl"),
                                 "vulnerabilities": vulnerabilities, "sourceCommit": evidence.get("sourceCommit")})
        return {"component": component, "version": version, "services": services,
                "searchedServices": searched, "withoutEvidence": without_evidence}

    # --- Capabilities ----------------------------------------------------------------

    def _capability(self, capability: str) -> dict[str, Any]:
        cap = self.cluster.find_capability(capability)
        if cap is None:
            names = ", ".join(c["kind"] for c in self.cluster.list_capabilities()) or "none yet"
            raise NotFound(f"There is no capability '{capability}'. Available: {names}.")
        return cap

    def _capability_team(self, cap: dict[str, Any], environment: str | None,
                         parameters: dict[str, Any]) -> tuple[str | None, str | None]:
        """(namespace, owner team) of a capability request."""
        if cap["scope"] != "Namespaced":
            return None, parameters.get("team")
        if not environment:
            raise golden_paths.InvalidRequest(f"{cap['kind']} lives in an environment: say which one.")
        env = self._environment(environment)
        if env is None:
            raise NotFound(f"Environment '{environment}' does not exist. Request it first.")
        return f"env-{environment}", authz.team_of_environment(env)

    def request_capability(self, identity: Identity, capability: str, name: str, environment: str | None = None,
                           parameters: dict[str, Any] | None = None) -> dict[str, Any]:
        _check_name(name, "name")
        parameters = parameters or {}
        if not isinstance(parameters, dict):
            raise golden_paths.InvalidRequest("parameters must be an object.")
        cap = self._capability(capability)
        namespace, team = self._capability_team(cap, environment, parameters)
        subject = f"{cap['kind']} {name}" + (f" in {namespace}" if namespace else "")
        try:
            authz.require_team(identity, team, f"request {cap['kind']}")
        except Forbidden as denied:
            self._deny(identity, denied, f"asked for {subject}", name, cap["kind"])
            raise
        manifest = self.cluster.capability_manifest(cap, name, namespace, parameters, identity.annotations())
        return self._create(identity, manifest, team, subject, name, cap["kind"], accepted=lambda: {
            "status": "accepted", "capability": cap["kind"], "name": name, "namespace": namespace,
            "outputs": cap["outputs"],
            "next_step": "Use get_capability_request to check when it is ready and what it returns.",
        })

    def get_capability_request(self, identity: Identity, capability: str, name: str,
                               environment: str | None = None) -> dict[str, Any]:
        cap = self._capability(capability)
        namespace, team = (None, None)
        if cap["scope"] == "Namespaced":
            namespace, team = self._capability_team(cap, environment, {})
        obj = self.cluster.get_resource(cap, name, namespace)
        if obj is None:
            raise NotFound(f"There is no {cap['kind']} '{name}'.")
        if cap["scope"] != "Namespaced":
            team = (obj.get("spec") or {}).get("team")
        authz.require_read(identity, team, f"{cap['kind']} {name}")
        return self.cluster.summarize_resource(obj)

    # --- Approvals ---------------------------------------------------------------------

    def _approval(self, identity: Identity, approval_id: str) -> dict[str, Any]:
        if not isinstance(approval_id, str) or not re.match(r"^[a-z0-9]([-a-z0-9]{0,60}[a-z0-9])?$", approval_id):
            raise golden_paths.InvalidRequest("The approval id is lowercase letters, numbers and dashes.")
        approval = self.cluster.get_approval(approval_id)
        if approval is None:
            raise NotFound(f"There is no approval request '{approval_id}'.")
        authz.require_read(identity, authz.approval_team(approval), f"approval request {approval_id}")
        return approval

    def _with_decision(self, identity: Identity, approval: dict[str, Any]) -> dict[str, Any]:
        """What the caller may do with it: the portal shows Approve only when it is allowed."""
        approval = dict(approval)
        approval.pop("manifest", None)
        approval["team"] = approval.get("team") or (approval.get("request") or {}).get("team")
        reason = (authz.why_cannot_decide(identity, approval, self.four_eyes)
                  if approval.get("status") == "pending" else "It has already been decided.")
        approval["can_decide"] = reason is None
        approval["cannot_decide_reason"] = reason
        return approval

    def get_approval(self, identity: Identity, approval_id: str) -> dict[str, Any]:
        return self._with_decision(identity, self._approval(identity, approval_id))

    def list_approvals(self, identity: Identity, status: str | None = None) -> list[dict[str, Any]]:
        """Approval requests of your teams (platform-team: all), with whether you may decide each one."""
        return [
            self._with_decision(identity, a) for a in self.cluster.list_approvals()
            if authz.can_read(identity, authz.approval_team(a)) and (status is None or a.get("status") == status)
        ]

    def decide_approval(self, identity: Identity, approval_id: str, decision: str, note: str = "") -> dict[str, Any]:
        """Approves or rejects an agent's request: approver role for the team, and four eyes.

        An approved request is created by the platform with approved-by set to the person; the
        guardrails that apply to everyone (cost, TTL, team membership) are still checked."""
        if decision not in ("approve", "reject"):
            raise golden_paths.InvalidRequest("decision must be approve or reject.")
        approval = self._approval(identity, approval_id)
        request = approval.get("request") or {}
        subject, kind = request.get("name") or approval_id, request.get("kind") or "Environment"
        if approval.get("status") != "pending":
            raise Conflict(f"Approval request {approval_id} was already {approval.get('status')} "
                           f"by {approval.get('decided_by') or 'someone'}.")
        try:
            authz.require_decide(identity, approval, self.four_eyes)
        except Forbidden as denied:
            self._record(identity, "ApprovalDenied", f"{identity.display} tried to {decision} {approval_id}: {denied}",
                         subject, kind, warning=True)
            raise
        result = self.cluster.decide_approval(approval_id, decision == "approve", identity.person,
                                              str(note or "")[:500])
        action = {"approved": "Approved", "rejected": "Rejected"}.get(result["status"], "ApprovalFailed")
        requester = result.get("agent") or "an agent"
        if result.get("on_behalf_of"):
            requester += f" for {result['on_behalf_of']}"
        message = f"{identity.person} {result['status']} the request of {requester}"
        if result.get("decision_note"):
            message += f": {result['decision_note']}"
        self._record(identity, action, message, subject, kind, warning=action != "Approved")
        return self._with_decision(identity, result)

    # --- Overview (portal AI Platform page) ---------------------------------------------

    def overview(self, identity: Identity) -> dict[str, Any]:
        """What the platform is doing, for the requester's teams (platform-team: everything)."""
        environments = [self.cluster.summarize_environment(e) for e in self.cluster.list_environments()]
        environments = [e for e in environments if authz.can_read(identity, e["team"])]
        visible = {e["name"] for e in environments}
        namespaces = {e.get("namespace") or f"env-{e['name']}" for e in environments}
        services = [self.cluster.summarize_spring_service(s) for s in self.cluster.list_spring_services()]
        if not (identity.in_platform_team and identity.kind != "autonomous"):
            services = [s for s in services if s["namespace"] in namespaces]
        approvals = self.list_approvals(identity)
        visible |= {(a.get("request") or {}).get("name") for a in approvals}
        everything = identity.in_platform_team and identity.kind != "autonomous"
        me = {identity.person, identity.agent} - {None}
        activity = [a for a in self.cluster.list_activity()
                    if everything or a["subject"] in visible or a.get("actor") in me or a.get("on_behalf_of") in me]
        return {
            "identity": identity.describe(),
            "scope": "all teams" if everything else ", ".join(identity.teams) or "no team",
            "environments": sorted(environments, key=lambda e: e["created_at"], reverse=True),
            "services": services,
            "approvals": approvals,
            "activity": activity[:20],
            "metrics": self.cluster.compute_metrics(environments, approvals, activity),
        }

    # --- Code Golden Paths -------------------------------------------------------------

    def create_repository(self, identity: Identity, golden_path: str, parameters: dict[str, Any]) -> dict[str, Any]:
        """Runs a code Golden Path: renders its skeleton and creates the repository."""
        path = self.catalog.get(golden_path)
        if path is None:
            raise golden_paths.InvalidRequest(
                f"There is no code Golden Path '{golden_path}'. Available: {', '.join(self.catalog) or 'none'}.")
        resolved = golden_paths.resolve_parameters(path, parameters, self.state)
        name = resolved.get("name", "")
        team = resolved.get("owner", "").split("/")[-1]
        try:
            authz.require_team(identity, team or None, f"create repositories with the {path.name} Golden Path")
            for p in path.parameters:
                if p.type == "environment" and resolved.get(p.name) and self.cluster is not None:
                    env = self.cluster.get_environment(resolved[p.name])
                    authz.require_team(identity, authz.team_of_environment(env),
                                       f"deliver into environment {resolved[p.name]}")
        except Forbidden as denied:
            self._deny(identity, denied, f"tried to create {name} ({path.name})", name, "Component")
            raise
        values = golden_paths.render_values(path, resolved, identity.requester)
        repository = golden_paths.render_repository(path, resolved)
        name = repository.get("name") or name
        files = golden_paths.render_skeleton(path, values)
        trailer = f"Requested-by: {identity.requester}"
        if identity.is_agent and identity.person:
            trailer += f"\nOn-behalf-of: user:default/{identity.person}"
        try:
            url = self.git.create_repository(
                name, repository.get("description", ""), files,
                message=f"Create {name} from the {path.name} Golden Path\n\n{trailer}")
        except GitServerError as failed:
            self._record(identity, "RequestFailed", f"{identity.display} could not create {name} ({path.name}): {failed}",
                         name, "Component", warning=True)
            raise
        self._record(identity, "RequestAccepted",
                     f"{identity.display} created {name} for team {team} from the {path.title} Golden Path",
                     name, "Component")
        return {
            "status": "created",
            "goldenPath": path.name,
            "name": name,
            "repository": url,
            "cloneUrl": f"{url}.git",
            "catalogEntity": f"component:default/{name}",
            "environment": resolved.get("environment") or None,
            "requestedBy": identity.requester,
            "onBehalfOf": identity.person if identity.is_agent else None,
        }

    # --- Capability proposals ----------------------------------------------------------

    def propose_capability(self, identity: Identity, definition: dict[str, Any],
                           requester_name: str | None = None) -> dict[str, Any]:
        """Validates a capability definition and opens its pull request."""
        try:
            authz.require_propose(identity)
        except Forbidden as denied:
            self._deny(identity, denied, "tried to propose a capability",
                       str((definition.get("metadata") or {}).get("name") or "capability"), "CapabilityDefinition")
            raise
        proposals.validate(definition)
        name = definition["metadata"]["name"]
        person = requester_name or identity.person or identity.requester
        title = f"New platform capability: {definition['metadata']['title']}"
        pull = self.git.propose_file(
            PLATFORM_REPOSITORY,
            proposals.DEFINITION_PATH.format(name=name),
            proposals.file_content(definition),
            title,
            proposals.pull_request_body(definition, person),
            author=(person, "platform@starterkit.local"),
        )
        self._record(identity, "CapabilityProposed",
                     f"{person} proposed the capability {name} (pull request #{pull['number']})",
                     name, "CapabilityDefinition")
        return {
            "status": "proposed",
            "name": name,
            "pullRequestUrl": pull["url"],
            "pullRequestNumber": pull["number"],
            "entityRef": f"resource:default/{name}.pr-{pull['number']}",
        }

    # --- Platform agents ---------------------------------------------------------------

    def list_agents(self) -> list[dict[str, Any]]:
        """The agents the platform runs for teams: what they do, their parameters and guardrails."""
        return [agent.describe() for agent in self.agents.values()]

    def run_agent(self, identity: Identity, name: str, parameters: dict[str, Any]) -> dict[str, Any]:
        """Starts a task of a platform agent on a repository of one of your teams."""
        agent = self.agents.get(name)
        if agent is None:
            raise golden_paths.InvalidRequest(
                f"There is no platform agent '{name}'. Available: {', '.join(sorted(self.agents)) or 'none'}.")
        values = agent.check(parameters or {})
        if agent.target == "platform":
            # It reads the repositories it is given and proposes in the platform
            # repository: work of the platform team, which reads every team's code.
            repository, team = platform_agents.PLATFORM_REPOSITORY, "platform-team"
            sources = [n for n in str(values.get("repositories", "")).split(",") if n]
            try:
                authz.require_team(identity, team, f"run the {agent.title}")
            except Forbidden as denied:
                self._deny(identity, denied, f"asked the {agent.title} to analyze {', '.join(sources)}",
                           repository, "PlatformAgent")
                raise
            missing = [n for n in sources if not self.git.repository_team(n)[0]]
            if missing:
                raise NotFound(f"There is no repository {', '.join(missing)} in the Git server.")
        else:
            repository = values["repository"]
            exists, team = self.git.repository_team(repository)
            if not exists:
                raise NotFound(f"There is no repository '{repository}' in the Git server.")
            try:
                authz.require_team(identity, team, f"run the {agent.title} on {repository}")
            except Forbidden as denied:
                self._deny(identity, denied, f"asked the {agent.title} to work on {repository}", repository,
                           "PlatformAgent")
                raise
        task_id = platform_agents.new_task_id()
        manifest = platform_agents.job_manifest(agent, task_id, values, team, identity)
        self.cluster.create_agent_job(manifest)
        task = manifest["metadata"]["name"]
        self._record(identity, "AgentTaskStarted",
                     f"{identity.display} asked the {agent.title} to work on {repository} (task {task})",
                     repository, "PlatformAgent")
        result = "a pull request" if agent.output == "pull-request" else "a review on the pull request"
        return {
            "status": "accepted", "task": task, "agent": name, "repository": repository, "team": team,
            "follow": platform_agents.follow_token(task),
            "next_step": f"The agent works for a few minutes and its result is {result}. Follow it with "
                         f"get_agent_task('{task}') (or GET /v1/agent-tasks/{task}).",
        }

    def get_agent_task(self, identity: Identity, task: str) -> dict[str, Any]:
        if not isinstance(task, str) or not TASK.match(task):
            raise golden_paths.InvalidRequest("task must be a task id such as version-upgrade-1a2b3c4d.")
        found = self.cluster.get_agent_job(task)
        if found is None:
            raise NotFound(f"There is no agent task '{task}'.")
        summary = platform_agents.summarize(*found)
        authz.require_read(identity, summary["team"], f"agent task {task}")
        return summary

    def follow_agent_task(self, task: str, token: str) -> dict[str, Any]:
        """A task read with the follow token its requester got when starting it (no access token)."""
        if not isinstance(task, str) or not TASK.match(task):
            raise golden_paths.InvalidRequest("task must be a task id such as version-upgrade-1a2b3c4d.")
        if not platform_agents.can_follow(task, token):
            raise Forbidden("The follow token is not valid for this task, or it expired: use get_agent_task.")
        found = self.cluster.get_agent_job(task)
        if found is None:
            raise NotFound(f"There is no agent task '{task}'.")
        return platform_agents.summarize(*found)

    def list_agent_tasks(self, identity: Identity, agent: str | None = None) -> list[dict[str, Any]]:
        tasks = [platform_agents.summarize(job, result) for job, result in self.cluster.list_agent_jobs()]
        tasks = [t for t in tasks if authz.can_read(identity, t["team"]) and (agent is None or t["agent"] == agent)]
        return sorted(tasks, key=lambda t: t.get("startedAt") or "", reverse=True)

    # --- Relation graph (cognitive layer) ----------------------------------------------
    # The catalog is open to everyone, like in the portal: anyone can ask what breaks if
    # something fails and who owns it. Live state is read only in environments of the
    # person's teams; elsewhere the answer says it has no live data.

    def _graph(self) -> Any:
        if self.relations is None:
            raise NotFound("The relation graph is not enabled in this platform.")
        return self.relations

    def _ask_graph(self, question: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        from relation_graph import UnknownNode

        try:
            return question()
        except UnknownNode as unknown:
            raise NotFound(str(unknown)) from None
        except GitServerError as failed:
            raise GitServerError(f"The catalog could not be read from the Git server: {failed}") from None

    def relation_graph(self, identity: Identity, sync: bool = False) -> dict[str, Any]:
        graph = self._graph()
        return self._ask_graph(graph.sync if sync else graph.summary)

    def impact(self, identity: Identity, name: str) -> dict[str, Any]:
        """What breaks if `name` fails (a component, a resource or an API), and which teams own it."""
        return self._ask_graph(lambda: self._graph().impact(name))

    def needs(self, identity: Identity, name: str) -> dict[str, Any]:
        """What a feature or a component needs, and how it is affected if each piece fails."""
        return self._ask_graph(lambda: self._graph().needs(name))

    def describe_piece(self, identity: Identity, name: str) -> dict[str, Any]:
        return self._ask_graph(lambda: self._graph().describe(name))

    def search_graph(self, identity: Identity, text: str) -> dict[str, Any]:
        text = str(text or "").strip()[:300]
        if not text:
            raise golden_paths.InvalidRequest("Say what to look for, for example q=stock.")
        return self._ask_graph(lambda: self._graph().search(text))

    def diagnose(self, identity: Identity, name: str, environment: str | None = None) -> dict[str, Any]:
        """What could be failing when `name` (a feature or a component) gives errors: the pieces it
        needs, ranked with their live state in the environment where they run."""
        if environment:
            _check_name(environment, "environment")
        readable: dict[str, bool] = {}

        def can_see(env_name: str) -> bool:
            if env_name not in readable:
                env = self.cluster.get_environment(env_name)
                readable[env_name] = env is not None and authz.can_read(identity, authz.team_of_environment(env))
            return readable[env_name]

        def live(pieces: list[Any]) -> dict[str, dict[str, Any]]:
            states: dict[str, dict[str, Any]] = {}
            for piece in pieces:
                where = environment or piece.environment
                if not where or not piece.workload:
                    states[piece.ref] = {"state": "unknown", "detail": "the catalog does not say where it runs"}
                elif not can_see(where):
                    states[piece.ref] = {"state": "unknown",
                                         "detail": f"environment {where} is not one of your teams' (or does not exist)"}
                else:
                    states[piece.ref] = self.cluster.workload_state(f"env-{where}", piece.workload)
            return states

        return self._ask_graph(lambda: self._graph().diagnose(name, live))
