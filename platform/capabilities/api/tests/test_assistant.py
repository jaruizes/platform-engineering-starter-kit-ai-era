"""The platform assistant: the platform's operations in conversation, with the person's identity,
and every change only after the person's yes. The model is a fake that plays a script."""

import json
from types import SimpleNamespace

from anthropic.types.beta import BetaTextBlock, BetaThinkingBlock, BetaToolUseBlock

from platform_api.assistant import Assistant, NoModelAccess, catalog
from platform_api.identity import Identity

from .test_server import bearer, client as api_client

MARTA = Identity("person", "marta", None, ("checkout",), ("developer",), "platformctl")


def text(value):
    return BetaTextBlock(type="text", text=value)


def call(name, arguments, id_="toolu_1"):
    return BetaToolUseBlock(type="tool_use", id=id_, name=name, input=arguments)


class FakeStream:
    def __init__(self, blocks, stop_reason):
        self.message = SimpleNamespace(
            content=blocks, stop_reason=stop_reason, model="claude-opus-5-5",
            usage=SimpleNamespace(input_tokens=1000, output_tokens=100, cache_read_input_tokens=0,
                                  cache_creation_input_tokens=0))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def __iter__(self):
        for block in self.message.content:
            if block.type == "text":
                yield SimpleNamespace(type="content_block_delta", delta=SimpleNamespace(type="text_delta",
                                                                                       text=block.text))

    def get_final_message(self):
        return self.message


class FakeModel:
    """Answers with the next response of its script and remembers what it was sent."""

    def __init__(self, *script):
        self.script = list(script)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self.stream))

    def stream(self, **params):
        self.requests.append(json.loads(json.dumps(params, default=str)))
        blocks = self.script.pop(0)
        stop = "tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn"
        return FakeStream(blocks, stop)


def assistant(platform, model):
    return Assistant(platform, lambda: (model, "claude-opus-5-5", True))


def run(platform, model, messages, decisions=None, who=MARTA):
    return list(assistant(platform, model).answer(who, messages, decisions))


def ask(question):
    return [{"role": "user", "content": question}]


def test_it_reads_the_platform_with_the_persons_identity_and_answers(platform):
    model = FakeModel([BetaThinkingBlock(type="thinking", thinking="Look first.", signature="sig"),
                       call("list_environments", {"team": ""})],
                      [text("Tienes `checkout-dev` y `agent-env`.")])
    events = run(platform, model, ask("¿Qué entornos tengo?"))
    tool = next(e for e in events if e["type"] == "tool")
    assert tool["name"] == "list_environments" and tool["ok"] and not tool["write"]
    assert "".join(e["text"] for e in events if e["type"] == "text") == "Tienes `checkout-dev` y `agent-env`."
    done = events[-1]
    assert done["type"] == "done" and done["usage"]["inputTokens"] == 2000
    # The conversation comes back whole, thinking blocks unchanged, for the next question.
    assert done["messages"][1]["content"][0] == {"type": "thinking", "thinking": "Look first.", "signature": "sig"}
    result = json.loads(done["messages"][2]["content"][0]["content"])
    assert {e["name"] for e in result} == {"checkout-dev", "agent-env"}      # not payments-dev: not her team
    first = model.requests[0]
    assert first["thinking"] == {"type": "adaptive"} and first["fallbacks"] == "default"
    assert "marta" in first["system"] and "checkout" in first["system"]
    assert {t["name"] for t in first["tools"]} >= {"overview", "catalog", "request_environment", "run_agent"}
    assert "decide_approval" not in {t["name"] for t in first["tools"]}
    # The API refuses more than 20 strict tools: only changes are strict.
    strict = {t["name"] for t in first["tools"] if t.get("strict")}
    assert len(strict) <= 20 and "request_environment" in strict and "overview" not in strict


def test_a_change_is_only_proposed_until_the_person_says_yes(platform):
    request = {"team": "checkout", "name": "pr-123", "purpose": "Test PR 123", "size": "small", "ttlHours": 8}
    model = FakeModel([text("Lo pido."), call("request_environment", request)])
    events = run(platform, model, ask("Necesito un entorno para la PR 123"))
    confirm = events[-1]
    assert confirm["type"] == "confirm"
    assert confirm["actions"] == [{"id": "toolu_1", "name": "request_environment", "input": request,
                                   "description": "Request environment pr-123 for checkout (small, 8 h): "
                                                  "Test PR 123"}]
    assert not platform.cluster.created

    model = FakeModel([text("Listo: `pr-123` está en marcha.")])
    events = run(platform, model, confirm["messages"], {"toolu_1": True})
    assert events[0]["type"] == "tool" and events[0]["ok"] and events[0]["write"]
    manifest, as_agent = platform.cluster.created[-1]
    assert manifest["metadata"]["name"] == "pr-123" and not as_agent      # the person's request, not an agent's
    assert events[-1]["type"] == "done"
    # The person did it, through the assistant: the audit trail says so.
    created = platform.record.events[-1]
    assert created["actor"] == "user:default/marta" and "marta (via platform assistant)" in created["message"]


def test_a_declined_change_does_not_run_and_the_model_hears_it(platform):
    model = FakeModel([call("delete_environment", {"name": "checkout-dev"})])
    confirm = run(platform, model, ask("Borra checkout-dev"))[-1]
    model = FakeModel([text("De acuerdo, no lo borro.")])
    events = run(platform, model, confirm["messages"], {"toolu_1": False})
    assert events[0]["declined"] and "checkout-dev" in platform.cluster.environments
    sent = model.requests[0]["messages"][-1]["content"][0]
    assert sent["tool_use_id"] == "toolu_1" and "declined" in sent["content"]


def test_without_a_decision_a_proposed_change_counts_as_declined(platform):
    model = FakeModel([call("delete_environment", {"name": "checkout-dev"})])
    confirm = run(platform, model, ask("Borra checkout-dev"))[-1]
    run(platform, FakeModel([text("Vale.")]), confirm["messages"], {})
    assert "checkout-dev" in platform.cluster.environments


def test_the_assistant_can_do_no_more_than_the_person(platform):
    request = {"team": "payments", "name": "pay-1", "purpose": "x", "size": "small", "ttlHours": 8}
    confirm = run(platform, FakeModel([call("request_environment", request)]), ask("Entorno para payments"))[-1]
    events = run(platform, FakeModel([text("No puedes: no estás en payments.")]), confirm["messages"],
                 {"toolu_1": True})
    assert not events[0]["ok"] and "Team scope" in events[0]["error"]
    assert not platform.cluster.created


def test_decisions_must_be_about_the_proposed_changes(platform):
    model = FakeModel([call("delete_environment", {"name": "checkout-dev"})])
    confirm = run(platform, model, ask("Borra checkout-dev"))[-1]
    events = run(platform, FakeModel(), confirm["messages"], {"toolu_other": True})
    assert events == [{"type": "error", "error": "There is no proposed change toolu_other."}]
    events = run(platform, FakeModel(), ask("hola"), {"toolu_1": True})
    assert events[0]["type"] == "error"
    assert run(platform, FakeModel(), [])[0]["type"] == "error"


def test_only_people_use_the_assistant(platform):
    agent = Identity("agent", "marta", "claude-code", ("checkout",), (), "claude-code")
    assert run(platform, FakeModel(), ask("hola"), who=agent)[0]["type"] == "error"


def test_without_model_access_it_says_what_to_do(platform):
    def no_access():
        raise NoModelAccess("The platform has no model access for its assistant.")

    events = list(Assistant(platform, no_access).answer(MARTA, ask("hola")))
    assert events == [{"type": "error", "error": "The platform has no model access for its assistant."}]


def test_the_catalog_says_what_breaks_if_a_component_fails(platform):
    def documents():
        return [
            {"kind": "Component", "repository": "legacy-orders-service",
             "metadata": {"name": "legacy-orders-service"},
             "spec": {"owner": "group:default/checkout", "providesApis": ["api:default/orders-api"]}},
            {"kind": "Component", "repository": "shipments-service", "metadata": {"name": "shipments-service"},
             "spec": {"owner": "checkout", "consumesApis": ["orders-api"]}},
            {"kind": "Component", "repository": "notifications-service",
             "metadata": {"name": "notifications-service"},
             "spec": {"owner": "group:default/crm", "dependsOn": ["component:default/shipments-service"]}},
            {"kind": "Location", "metadata": {"name": "ignored"}, "spec": {}},
        ]

    platform.git.catalog_documents = documents
    found = {c["name"]: c for c in catalog(platform)["components"]}
    assert found["legacy-orders-service"]["dependents"] == ["shipments-service"]
    assert found["shipments-service"]["dependents"] == ["notifications-service"]
    assert found["notifications-service"]["owner"] == "crm"
    near = [c["name"] for c in catalog(platform, "shipments-service")["components"]]
    assert near[0] == "shipments-service" and set(near) == {"shipments-service", "notifications-service"}


def test_it_reads_the_engineering_standards(platform):
    model = FakeModel([call("list_standards", {})], [call("read_standard", {"path": "../../../README.md"},
                                                          "toolu_2")], [text("…")])
    events = run(platform, model, ask("¿Cómo se hace un servicio?"))
    listed, read = [e for e in events if e["type"] == "tool"]
    assert listed["ok"] and not read["ok"]                         # nothing outside the standards
    standards = json.loads(model.requests[1]["messages"][2]["content"][0]["content"])
    assert "docs/backend-spring-v2/architecture.md" in standards["documents"]


def test_the_http_endpoint_streams_json_lines(platform, monkeypatch):
    model = FakeModel([call("whoami", {})], [text("Eres marta.")])
    monkeypatch.setattr("platform_api.assistant.model_client", lambda: (model, "claude-opus-5-5", True))
    api = api_client(platform)
    with api.stream("POST", "/v1/assistant", headers=bearer("marta"), json={"messages": ask("¿Quién soy?")}) as r:
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/x-ndjson")
        events = [json.loads(line) for line in r.iter_lines() if line]
    assert [e["type"] for e in events] == ["tool", "text", "done"]
    assert api.post("/v1/assistant", json={"messages": ask("x")}).status_code == 401
    assert api.post("/v1/assistant", headers=bearer("martas-agent"),
                    json={"messages": ask("x")}).status_code == 403
