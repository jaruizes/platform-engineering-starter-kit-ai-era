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
    "/v1/relation-graph/impact?name=shop-inventory": {
        "target": {"ref": "component:shop-inventory", "name": "shop-inventory", "type": "service", "owner": "retail",
                   "runbook": "http://git/runbook"},
        "features": [{"name": "feature-comprar", "title": "Comprar", "owner": "checkout", "severity": "down",
                      "why": "stops working: it needs shop-inventory synchronously"}],
        "unaffectedFeatures": ["feature-seguir-mi-envio"],
        "components": [{"name": "shop-orders", "owner": "checkout", "severity": "down",
                        "path": ["shop-orders", "shop-inventory-api", "shop-inventory"]},
                       {"name": "shop-shipments", "owner": "checkout", "severity": "degraded",
                        "path": ["shop-shipments", "order-paid", "shop-orders"]}],
        "teams": [{"team": "checkout", "affected": ["Comprar", "shop-orders"]}]},
    "/v1/relation-graph/needs?name=Comprar": {
        "target": {"name": "feature-comprar", "title": "Comprar"},
        "needs": [{"name": "shop-inventory", "type": "service", "owner": "retail", "ifItFails": "down",
                   "path": ["feature-comprar", "shop-inventory"]}]},
    "/v1/relation-graph/diagnosis?name=Comprar": {
        "target": {"name": "feature-comprar", "title": "Comprar"},
        "conclusion": "Most likely cause: shop-inventory (down, and nothing it needs is down).",
        "candidates": [{"name": "shop-inventory", "owner": "retail", "state": "down", "verdict": "likely cause",
                        "detail": "no pods running", "runbook": "http://git/runbook"},
                       {"name": "shop-orders", "owner": "checkout", "state": "up", "verdict": "working",
                        "detail": "1/1 pods ready"}]},
    "/v1/relation-graph/search?q=stock": {"query": "stock", "method": "full-text", "results": [
        {"name": "shop-inventory", "kind": "Component", "owner": "retail", "description": "Products and stock",
         "features": ["Comprar"]}]},
    "/v1/relation-graph": {"backend": "falkordb", "semanticSearch": "full-text index", "syncedAt": NOW,
                           "relations": 40, "nodes": {"Feature": 3, "Component": 7},
                           "features": [{"name": "feature-comprar", "title": "Comprar", "description": "Buy"}]},
    "/v1/golden-paths": [{"name": "spring-service", "description": "A service",
                          "parameters": [{"name": "name", "required": True}, {"name": "size", "default": "s"}]}],
}
COMMANDS = [["whoami"], ["overview"], ["status"], ["environments"], ["agents"], ["agent", "tasks"],
            ["agent", "status", "api-docs-2"], ["supply-chain", "notifications-service"],
            ["component", "commons-text"], ["approvals"], ["golden-paths"],
            ["agent", "run", "capability-proposer", "repositories=a,b"], ["impact", "shop-inventory"],
            ["needs", "Comprar"], ["diagnose", "Comprar"], ["find", "stock"], ["graph"]]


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


def test_what_breaks_is_said_with_the_chain_and_the_teams(platform, monkeypatch, capsys):
    monkeypatch.setattr(ctl, "COLOR", False)
    ctl.main(["impact", "shop-inventory"])
    out = capsys.readouterr().out
    assert "If shop-inventory fails" in out and "Comprar" in out and "down" in out
    assert "shop-orders → shop-inventory-api → shop-inventory" in out and "Who to call" in out
    ctl.main(["diagnose", "Comprar"])
    out = capsys.readouterr().out
    assert "Most likely cause: shop-inventory" in out and "likely cause" in out and "http://git/runbook" in out


def script(*answers):
    """The assistant's answers, one stream of events per request, and what was sent."""
    sent = []

    def send(messages, decisions):
        sent.append((messages, decisions))
        yield from answers[len(sent) - 1]
    return send, sent


PROPOSAL = {"type": "confirm", "messages": [{"role": "user", "content": "borra pr-1"},
                                            {"role": "assistant", "content": [{"type": "tool_use", "id": "t1"}]}],
            "actions": [{"id": "t1", "name": "delete_environment", "input": {"name": "pr-1"},
                         "description": "Delete environment pr-1 and everything in it"}]}


@pytest.mark.parametrize("color", [True, False])
def test_ask_shows_what_it_reads_and_its_answer(monkeypatch, capsys, color):
    monkeypatch.setattr(ctl, "COLOR", color)
    send, sent = script([
        {"type": "tool", "name": "list_environments", "input": {"team": "checkout"}, "ok": True},
        {"type": "text", "text": "Tienes `checkout-dev`"}, {"type": "text", "text": ", que está **listo**."},
        {"type": "done", "messages": [{"role": "user", "content": "x"}],
         "usage": {"inputTokens": 1500, "outputTokens": 500, "estimatedCostUsd": 0.016,
                   "models": ["claude-opus-5-5"]}}])
    conversation = ctl.Conversation(send=send)
    assert conversation.ask("¿Qué entornos tengo?")
    out = capsys.readouterr().out
    assert "list_environments team=checkout" in out and "listo" in out and "**" not in out
    assert "claude-opus-5-5 · 2.0k tokens · ~$0.016" in out
    assert ("\x1b[36mcheckout-dev\x1b[0m" in out) == color
    assert sent[0] == ([{"role": "user", "content": "¿Qué entornos tengo?"}], None)
    assert conversation.messages == [{"role": "user", "content": "x"}]


def test_a_change_runs_only_after_yes(monkeypatch, capsys):
    monkeypatch.setattr(ctl, "COLOR", False)
    done = {"type": "done", "messages": [], "usage": {}}
    for reply, decided in ((True, {"t1": True}), (False, {"t1": False})):
        send, sent = script([PROPOSAL], [{"type": "tool", "name": "delete_environment", "input": {"name": "pr-1"},
                                          "write": True, "ok": reply, "declined": not reply,
                                          "result": {"status": "deleted"}}, done])
        ctl.Conversation(send=send, confirm=lambda prompt: reply).ask("borra pr-1")
        assert sent[1] == (PROPOSAL["messages"], decided)
    out = capsys.readouterr().out
    assert out.count("? Delete environment pr-1 and everything in it") == 2
    assert "● deleted delete_environment name=pr-1" in out and "○ delete_environment not done" in out


def test_json_never_says_yes(monkeypatch, capsys):
    send, sent = script([PROPOSAL])
    ctl.Conversation(send=send, raw=True, confirm=lambda prompt: pytest.fail("asked")).ask("borra pr-1")
    assert len(sent) == 1 and json.loads(capsys.readouterr().out)["type"] == "confirm"


def test_errors_are_shown_and_the_conversation_is_kept(monkeypatch, capsys):
    monkeypatch.setattr(ctl, "COLOR", False)
    send, _ = script([{"type": "error", "error": "The platform has no model access for its assistant."}])
    conversation = ctl.Conversation(send=send)
    conversation.messages = [{"role": "user", "content": "antes"}]
    assert not conversation.ask("hola")
    assert "no model access" in capsys.readouterr().out
    assert conversation.messages == [{"role": "user", "content": "antes"}]


def test_chat_keeps_the_conversation_until_new(monkeypatch, capsys):
    monkeypatch.setattr(ctl, "COLOR", False)
    lines = iter(["¿quién soy?", "/new", "/exit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(lines))
    send, sent = script([{"type": "done", "messages": [{"role": "user", "content": "¿quién soy?"},
                                                         {"role": "assistant", "content": "marta"}], "usage": {}}])
    conversation = ctl.Conversation(send=send)
    conversation.chat()
    assert len(sent) == 1 and conversation.messages == []
    assert "New conversation." in capsys.readouterr().out
