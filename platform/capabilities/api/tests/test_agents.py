import json

import pytest

from platform_api import agents
from platform_api.git_server import owner_team
from platform_api.golden_paths import InvalidRequest
from platform_api.service import Forbidden, NotFound

from .conftest import ANA, CI_AGENT, LUIS, MARTA, MARTAS_AGENT

P = "platform.starterkit.dev/"


def test_the_platform_offers_its_agents_to_people_and_agents(platform):
    offered = {a["name"]: a for a in platform.list_agents()}
    assert set(offered) == {"api-docs", "capability-proposer", "pr-review", "service-docs", "version-upgrade", "vulnerability-fix"}
    assert offered["pr-review"]["output"] == "review"
    assert offered["pr-review"]["parameters"]["pullRequest"]["type"] == "integer"
    assert any(g.startswith("GR-1: Never approves") for g in offered["pr-review"]["guardrails"])
    assert {"version-upgrade", "api-docs"} <= {o["name"] for o in platform.list_offering()}


def test_an_agent_runs_an_agent_for_its_person_as_a_job(platform):
    result = platform.run_agent(MARTAS_AGENT, "version-upgrade",
                                {"repository": "http://localhost:3000/platform/legacy-orders-service.git"})
    assert (result["status"], result["repository"], result["team"]) == ("accepted", "legacy-orders-service", "checkout")
    manifest, _ = platform.cluster.jobs[result["task"]]
    meta = manifest["metadata"]
    assert meta["namespace"] == "platform-agents" and meta["labels"][P + "team"] == "checkout"
    assert meta["annotations"][P + "agent"] == "claude-code" and meta["annotations"][P + "on-behalf-of"] == "marta"
    pod = manifest["spec"]["template"]["spec"]
    assert pod["automountServiceAccountToken"] is False
    env = {e["name"]: e for e in pod["containers"][0]["env"]}
    # Empty optional parameters take the defaults of the definition in the runner.
    assert json.loads(env["AGENT_PARAMETERS"]["value"]) == {"repository": "legacy-orders-service"}
    assert env["GIT_PASSWORD"]["valueFrom"]["secretKeyRef"]["name"] == "agent-version-upgrade-git"
    assert env["AGENT_REQUESTED_BY"]["value"] == "claude-code for marta"
    event = platform.record.events[-1]
    assert event["action"] == "AgentTaskStarted" and "Component Version Upgrader to work on legacy-orders-service" in event["message"]


def test_only_the_teams_of_the_repository_run_agents_on_it(platform):
    with pytest.raises(Forbidden, match="not checkout"):
        platform.run_agent(LUIS, "api-docs", {"repository": "shipments-service"})
    assert platform.record.events[-1]["action"] == "RequestDenied"
    # Without an owner team only platform-team people may, never an agent.
    with pytest.raises(Forbidden):
        platform.run_agent(MARTA, "api-docs", {"repository": "no-catalog"})
    assert platform.run_agent(ANA, "api-docs", {"repository": "no-catalog"})["team"] is None
    with pytest.raises(NotFound):
        platform.run_agent(MARTA, "api-docs", {"repository": "nowhere"})
    assert platform.cluster.jobs and all(m["metadata"]["labels"][P + "team"] == "platform-team"
                                         for m, _ in platform.cluster.jobs.values())


def test_parameters_are_checked_before_anything_runs(platform):
    for agent, parameters, error in [
        ("cobol-agent", {"repository": "x"}, "no platform agent"),
        ("pr-review", {"repository": "legacy-orders-service"}, "pullRequest is required"),
        ("pr-review", {"repository": "legacy-orders-service", "pullRequest": "two"}, "must be a number"),
        ("api-docs", {"repository": "a b"}, "name of a repository"),
        ("api-docs", {"repository": "shipments-service", "rm": "-rf"}, "no parameter rm"),
        ("vulnerability-fix", {"repository": "shipments-service", "minimumSeverity": "urgent"}, "must be one of"),
    ]:
        with pytest.raises(InvalidRequest, match=error):
            platform.run_agent(MARTA, agent, parameters)
    assert platform.cluster.jobs == {}


def test_the_remediation_agent_takes_a_severity_in_any_case(platform):
    result = platform.run_agent(MARTA, "vulnerability-fix", {"repository": "shipments-service",
                                                              "minimumSeverity": "critical"})
    manifest, _ = platform.cluster.jobs[result["task"]]
    env = {e["name"]: e.get("value") for e in manifest["spec"]["template"]["spec"]["containers"][0]["env"]}
    assert json.loads(env["AGENT_PARAMETERS"]) == {"repository": "shipments-service", "minimumSeverity": "CRITICAL"}
    assert platform.list_agents()[-1]["parameters"]["minimumSeverity"]["enum"][0] == "CRITICAL"


def test_tasks_report_their_result_only_to_the_teams_that_can_read_them(platform):
    task = platform.run_agent(MARTA, "pr-review", {"repository": "legacy-orders-service", "pullRequest": 1})["task"]
    assert platform.get_agent_task(MARTA, task)["status"] == "running"
    manifest, _ = platform.cluster.jobs[task]
    manifest["status"] = {"succeeded": 1, "completionTime": "2026-12-03T10:05:00Z"}
    platform.cluster.jobs[task] = (manifest, {"status": "succeeded", "output": "review", "verdict": "comment"})
    seen = platform.get_agent_task(CI_AGENT, task)
    assert (seen["status"], seen["result"]["verdict"], seen["requestedBy"]) == ("succeeded", "comment",
                                                                                 "user:default/marta")
    assert platform.get_agent_task(ANA, task)["agent"] == "pr-review"
    with pytest.raises(Forbidden):
        platform.get_agent_task(LUIS, task)
    assert platform.list_agent_tasks(LUIS) == [] and len(platform.list_agent_tasks(MARTA)) == 1
    with pytest.raises(NotFound):
        platform.get_agent_task(MARTA, "pr-review-00000000")


def test_a_job_that_failed_without_reporting_says_so():
    job = {"metadata": {"name": "api-docs-1", "labels": {}, "annotations": {}}, "status": {"failed": 1}}
    assert "stopped before it reported" in agents.summarize(job, None)["result"]["error"]
    failed = agents.summarize({"metadata": {}, "status": {"succeeded": 1}}, {"status": "failed", "error": "x"})
    assert failed["status"] == "failed"


def test_the_owner_team_comes_from_the_catalog_info():
    assert owner_team("kind: Component\nspec:\n  owner: group:default/checkout\n") == "checkout"
    assert owner_team("kind: API\nspec: {owner: payments}\n---\nkind: Component\nspec: {owner: retail}\n") == "retail"
    assert owner_team("not: [valid") is None and owner_team("kind: Component\n") is None


def test_only_the_platform_team_asks_for_capability_proposals_in_the_platform_repository(platform):
    with pytest.raises(Forbidden, match="not platform-team"):
        platform.run_agent(MARTA, "capability-proposer", {"repositories": "legacy-orders-service"})
    assert platform.record.events[-1]["action"] == "RequestDenied"
    with pytest.raises(NotFound, match="nowhere"):
        platform.run_agent(ANA, "capability-proposer", {"repositories": "shipments-service, nowhere"})
    with pytest.raises(InvalidRequest, match="between 1 and 10"):
        platform.run_agent(ANA, "capability-proposer", {"repositories": ",".join(f"r{i}" for i in range(11))})
    result = platform.run_agent(ANA, "capability-proposer", {
        "repositories": "http://localhost:3000/platform/legacy-orders-service.git shipments-service,shipments-service",
        "focus": "caches"})
    assert (result["repository"], result["team"]) == ("platform-starter-kit", "platform-team")
    manifest, _ = platform.cluster.jobs[result["task"]]
    env = {e["name"]: e.get("value") for e in manifest["spec"]["template"]["spec"]["containers"][0]["env"]}
    assert json.loads(env["AGENT_PARAMETERS"]) == {"repositories": "legacy-orders-service,shipments-service",
                                                   "focus": "caches"}
    assert env["PLATFORM_REPOSITORY"] == "platform-starter-kit"
    assert manifest["metadata"]["annotations"][P + "repository"] == "platform-starter-kit"
