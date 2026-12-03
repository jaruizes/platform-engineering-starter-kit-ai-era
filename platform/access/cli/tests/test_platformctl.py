"""platformctl renders every answer of the platform API: in color on a terminal,
plain without one, and as JSON with --json."""
import importlib.util
import json
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("platformctl", Path(__file__).resolve().parents[1] / "platformctl.py")
ctl = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ctl)

NOW = "2026-12-03T10:00:00Z"
ANSWERS = {
    "/v1/me": {"kind": "person", "person": "marta", "agent": None, "teams": ["checkout"], "roles": ["developer"],
               "channel": "platformctl", "agentChain": [], "requester": "user:default/marta"},
    "/v1/overview": {
        "identity": {"person": "marta"}, "scope": "checkout",
        "environments": [{"name": "checkout-dev", "team": "checkout", "size": "small", "ready": True,
                          "requested_by": "marta", "expires_at": NOW, "estimated_daily_cost_eur": 0.5}],
        "services": [{"name": "orders", "namespace": "env-checkout-dev", "ready": False, "replicas": 1}],
        "approvals": [{"id": "load-1", "status": "pending", "team": "checkout", "agent": "claude-code",
                       "on_behalf_of": "marta", "request": {"name": "load", "size": "large"}, "can_decide": False,
                       "cannot_decide_reason": "four eyes"}],
        "activity": [{"time": NOW, "action": "RequestDenied", "message": "luis was denied", "warning": True}],
        "metrics": {"denied_by_policy": 1, "daily_cost_eur": 0.5, "agent_share": 0}},
    "/v1/environments": [],
    "/v1/agents": [{"name": "capability-proposer", "title": "New Capabilities Proposer", "output": "pull-request",
                    "target": "platform", "description": "Proposes capabilities.",
                    "parameters": {"repositories": {"required": True, "description": "Repos"}}}],
    "/v1/agent-tasks": [{"task": "api-docs-1", "status": "failed", "repository": "shipments-service",
                         "requestedBy": "user:default/marta", "startedAt": NOW,
                         "result": {"status": "failed", "error": "no model access"}}],
    "/v1/agent-tasks/api-docs-2": {
        "task": "api-docs-2", "agent": "api-docs", "repository": "shipments-service", "status": "succeeded",
        "requestedBy": "user:default/marta", "startedAt": NOW,
        "result": {"status": "succeeded", "output": "pull-request", "summary": "Documented 4 endpoints",
                   "pullRequest": {"url": "http://localhost:3000/platform/shipments-service/pulls/2"},
                   "turns": 12, "usage": {"models": ["claude-opus-5-5"], "estimatedCostUsd": 0.4}}},
    "/v1/services/notifications-service/supply-chain": {
        "service": "notifications-service", "status": "failed", "sourceCommit": "abcdef1234567890",
        "counts": {"CRITICAL": 1, "HIGH": 1}, "fixable": 2, "sbom": {"components": 80, "url": "http://x/bom"},
        "findings": [{"severity": "CRITICAL", "id": "CVE-2022-42889", "package": "commons-text", "installed": "1.9",
                      "fixed": "1.10.0", "blocking": True}]},
    "/v1/components?name=commons-text": {"services": [{"service": "notifications-service", "team": "checkout",
                                                       "component": "commons-text", "version": "1.9",
                                                       "vulnerabilities": ["CVE-2022-42889"]}],
                                         "searchedServices": 3, "withoutEvidence": ["orders"]},
    "/v1/approvals?status=pending": [],
    "/v1/golden-paths": [{"name": "spring-service", "description": "A service",
                          "parameters": [{"name": "name", "required": True}, {"name": "size", "default": "s"}]}],
}
COMMANDS = [["whoami"], ["overview"], ["status"], ["environments"], ["agents"], ["agent", "tasks"],
            ["agent", "status", "api-docs-2"], ["supply-chain", "notifications-service"],
            ["component", "commons-text"], ["approvals"], ["golden-paths"],
            ["agent", "run", "capability-proposer", "repositories=a,b"]]


@pytest.fixture
def platform(monkeypatch):
    def call(method, path, body=None):
        if method == "POST":
            return {"status": "accepted", "task": "capability-proposer-1", "repository": "platform-starter-kit",
                    "follow": "secret", "next_step": "Follow it."}
        return ANSWERS[path]
    monkeypatch.setattr(ctl, "call", call)


@pytest.mark.parametrize("color", [True, False])
@pytest.mark.parametrize("command", COMMANDS, ids=lambda c: " ".join(c))
def test_every_command_renders_with_and_without_color(platform, monkeypatch, capsys, command, color):
    monkeypatch.setattr(ctl, "COLOR", color)
    ctl.main(command)
    out = capsys.readouterr().out
    assert out.strip()
    assert ("\x1b[" in out) == color
    assert "secret" not in out  # the follow token is not shown


def test_json_prints_the_answer_as_it_is(platform, capsys):
    ctl.main(["--json", "agent", "status", "api-docs-2"])
    assert json.loads(capsys.readouterr().out) == ANSWERS["/v1/agent-tasks/api-docs-2"]


def test_what_matters_is_on_screen(platform, monkeypatch, capsys):
    monkeypatch.setattr(ctl, "COLOR", False)
    ctl.main(["overview"])
    out = capsys.readouterr().out
    assert "1 waiting for a person" in out and "checkout-dev" in out and "luis was denied" in out
    ctl.main(["supply-chain", "notifications-service"])
    out = capsys.readouterr().out
    assert "CVE-2022-42889" in out and "blocks" in out and "agent run vulnerability-fix" in out
    ctl.main(["agent", "status", "api-docs-2"])
    out = capsys.readouterr().out
    assert "pulls/2" in out and "claude-opus-5-5" in out and "Documented 4 endpoints" in out
