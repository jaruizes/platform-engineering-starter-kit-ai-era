"""platformctl is a thin channel: it sends the request and shows the answer."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("platformctl", ROOT / "platform/access/cli/platformctl.py")
platformctl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(platformctl)


def test_create_sends_the_parameters_not_who_asks(monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(platformctl, "call", lambda method, path, body=None: sent.append((method, path, body))
                        or {"status": "created"})
    platformctl.main(["--json", "create", "spring-service", "name=loyalty-points", "description=Loyalty points"])
    # Who asks comes from the token.
    assert sent == [("POST", "/v1/golden-paths/spring-service/repositories", {
        "parameters": {"name": "loyalty-points", "description": "Loyalty points"}})]
    assert json.loads(capsys.readouterr().out)["status"] == "created"


def test_propose_reads_the_definition(monkeypatch, tmp_path):
    sent = []
    monkeypatch.setattr(platformctl, "call", lambda method, path, body=None: sent.append(body) or {})
    definition = ROOT / "platform/capabilities/infrastructure/postgres-database/capability.yaml"
    platformctl.main(["propose", str(definition), "--name", "Ana"])
    assert sent[0]["definition"]["metadata"]["name"] == "postgres-database"
    assert sent[0]["requesterName"] == "Ana"


def test_rejects_parameters_without_a_value():
    with pytest.raises(SystemExit, match="key=value"):
        platformctl.main(["create", "spring-service", "loyalty-points"])


def test_sends_the_signed_in_token(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.delenv("PLATFORM_TOKEN", raising=False)
    with pytest.raises(SystemExit, match="Not signed in"):
        platformctl.access_token()
    platformctl._save("platformctl", {"access_token": "abc", "refresh_token": "r", "expires_in": 300})
    assert platformctl.access_token() == "abc"
    assert oct(platformctl._token_file("platformctl").stat().st_mode)[-3:] == "600"
    sent = []

    class Response:
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return b'{"kind": "person"}'

    monkeypatch.setattr(platformctl.urllib.request, "urlopen", lambda request, timeout: sent.append(request) or Response())
    assert platformctl.call("GET", "/v1/me") == {"kind": "person"}
    assert sent[0].get_header("Authorization") == "Bearer abc"


def test_requests_environments(monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(platformctl, "call", lambda method, path, body=None: sent.append((method, path, body)) or {})
    platformctl.main(["request-environment", "checkout", "pr-1", "Test PR 1", "--size", "medium", "--ttl", "24"])
    platformctl.main(["delete-environment", "pr-1"])
    assert sent == [("POST", "/v1/environments", {"team": "checkout", "name": "pr-1", "purpose": "Test PR 1",
                                                  "size": "medium", "ttlHours": 24}),
                    ("DELETE", "/v1/environments/pr-1", None)]


def test_approvals(monkeypatch, capsys):
    sent = []
    pending = [{"id": "load-test-1a2b", "status": "pending", "team": "checkout", "agent": "claude-code",
                "on_behalf_of": "marta", "request": {"kind": "Environment", "name": "load-test", "size": "large"},
                "can_decide": False, "cannot_decide_reason": "Four eyes: marta cannot decide"}]
    monkeypatch.setattr(platformctl, "call",
                        lambda method, path, body=None: sent.append((method, path, body)) or
                        (pending if method == "GET" else {"status": "approved"}))
    platformctl.main(["approvals"])
    assert "claude-code for marta" in capsys.readouterr().out
    platformctl.main(["approve", "load-test-1a2b", "--note", "ok"])
    platformctl.main(["reject", "load-test-1a2b"])
    assert sent == [("GET", "/v1/approvals?status=pending", None),
                    ("POST", "/v1/approvals/load-test-1a2b/decision", {"decision": "approve", "note": "ok"}),
                    ("POST", "/v1/approvals/load-test-1a2b/decision", {"decision": "reject", "note": ""})]


def test_login_uses_pkce_in_the_device_flow(monkeypatch):
    import base64
    import hashlib
    posts, saved = [], []

    def post(url, data):
        posts.append((url, data))
        if url.endswith("/auth/device"):
            return {"device_code": "dc", "user_code": "ABCD", "verification_uri": "http://kc/device", "interval": 0}
        return {"access_token": "t"}

    monkeypatch.setattr(platformctl, "_post_form", post)
    monkeypatch.setattr(platformctl, "_save", lambda client, tokens: saved.append(client))
    monkeypatch.setattr(platformctl.time, "sleep", lambda seconds: None)
    platformctl.login("platformctl")
    device, token = posts[0][1], posts[1][1]
    # The realm requires S256 PKCE on the person-facing clients, device flow included.
    assert device["code_challenge_method"] == "S256"
    expected = base64.urlsafe_b64encode(hashlib.sha256(token["code_verifier"].encode()).digest()).rstrip(b"=").decode()
    assert device["code_challenge"] == expected
    assert saved == ["platformctl"]


def test_agent_run_sends_the_parameters(monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(platformctl, "call", lambda method, path, body=None: sent.append((method, path, body))
                        or {"status": "accepted", "task": "pr-review-1"})
    platformctl.main(["agent", "run", "pr-review", "repository=legacy-orders-service", "pullRequest=1"])
    platformctl.main(["agent", "status", "pr-review-1"])
    assert sent == [("POST", "/v1/agents/pr-review/tasks",
                     {"parameters": {"repository": "legacy-orders-service", "pullRequest": "1"}}),
                    ("GET", "/v1/agent-tasks/pr-review-1", None)]


def test_supply_chain_and_component(monkeypatch, capsys):
    answers = {
        "/v1/services/notifications-service/supply-chain": {
            "service": "notifications-service", "status": "failed", "sourceCommit": "0123456789abcdef",
            "sbom": {"components": 48, "url": "http://git/sbom.cdx.json"}, "fixable": 2,
            "counts": {"CRITICAL": 1, "HIGH": 1},
            "findings": [{"id": "CVE-2022-42889", "severity": "CRITICAL", "package": "org.apache.commons:commons-text",
                          "installed": "1.9", "fixed": "1.10.0", "blocking": True}]},
        "/v1/components?name=commons-text": {
            "services": [{"service": "notifications-service", "team": "checkout",
                          "component": "org.apache.commons:commons-text", "version": "1.9",
                          "vulnerabilities": ["CVE-2022-42889"]}],
            "searchedServices": 3, "withoutEvidence": ["legacy-orders-service"]},
    }
    monkeypatch.setattr(platformctl, "call", lambda method, path, body=None: answers[path])
    platformctl.main(["supply-chain", "notifications-service"])
    platformctl.main(["component", "commons-text"])
    out = capsys.readouterr().out
    assert "1 critical  1 high" in out and "CVE-2022-42889" in out and "blocks" in out
    assert "1 of 3 services of your teams" in out and "Without SBOM yet: legacy-orders-service" in out


def test_a_conversation_end_to_end_asks_before_changing_anything(platform, monkeypatch, capsys):
    """platformctl ask against the real endpoint (the model is a fake): it reads, proposes a change,
    the person says yes in the terminal and the platform does it as that person."""
    from .test_assistant import FakeModel, call, text
    from .test_server import bearer, client

    request = {"team": "checkout", "name": "pr-7", "purpose": "PR 7", "size": "small", "ttlHours": 4}
    model = FakeModel([call("list_environments", {"team": "checkout"})],
                      [text("Pido `pr-7`."), call("request_environment", request, "toolu_2")],
                      [text("Hecho.")])
    monkeypatch.setattr("platform_api.assistant.model_client", lambda: (model, "claude-opus-5-5", True))
    api = client(platform)

    def stream(path, body):
        with api.stream("POST", path, headers=bearer("marta"), json=body) as response:
            assert response.status_code == 200
            lines = [json.loads(line) for line in response.iter_lines() if line]
        yield from lines

    asked = []
    monkeypatch.setattr(platformctl, "stream", stream)
    monkeypatch.setattr(platformctl, "COLOR", False)
    conversation = platformctl.Conversation(confirm=lambda prompt: asked.append(prompt) or True)
    assert conversation.ask("Necesito un entorno para la PR 7")
    out = capsys.readouterr().out
    assert "· list_environments team=checkout" in out
    assert "? Request environment pr-7 for checkout (small, 4 h): PR 7" in out
    assert "● accepted request_environment" in out and "Hecho." in out
    assert len(asked) == 1
    assert platform.cluster.created[-1][0]["metadata"]["name"] == "pr-7"
    # The next question carries the whole conversation.
    assert conversation.messages[-1] == {"role": "assistant", "content": [{"type": "text", "text": "Hecho."}]}
