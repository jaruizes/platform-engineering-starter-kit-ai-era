"""Acceptance tests for the message-broker capability.

One test per acceptance criterion in capability.yaml, named after its id
(test_ac_<n>_...). Criteria checked "as: both" run as a person (kubectl) and
as an AI agent (platform MCP server). They need a platform from `make up`.
"""

import base64

import e2e

KIND, PLURAL = "MessageBroker", "messagebrokers"
RESOURCE = f"{PLURAL}.{e2e.GROUP}"
IMAGE = "apache/kafka:4.1.1"


def connection(namespace: str, name: str) -> dict[str, str] | None:
    secret = e2e.get("secret", f"{name}-kafka-connection", namespace)
    if not secret:
        return None
    return {k: base64.b64decode(v).decode() for k, v in secret.get("data", {}).items()}


def ready(namespace: str, name: str) -> bool:
    broker = e2e.get(RESOURCE, name, namespace) or {}
    return any(c["type"] == "Ready" and c["status"] == "True"
               for c in broker.get("status", {}).get("conditions", []))


def kafka(namespace: str, bootstrap: str, script: str, timeout: int = 180):
    """Runs Kafka's own tools from a new pod. It retries for a while: a new pod's network
    policies can take a few seconds to include it."""
    retried = f'for i in 1 2 3 4 5 6; do ( {script} ) && exit 0; sleep 3; done; exit 1'
    return e2e.run_pod(namespace, IMAGE, ["sh", "-c", retried],
                       env={"BOOTSTRAP": bootstrap, "KAFKA_HEAP_OPTS": "-Xmx64m"}, timeout=timeout)


def delete(namespace: str, name: str) -> None:
    e2e.kubectl("delete", RESOURCE, name, "-n", namespace, "--ignore-not-found", "--wait=true", "--timeout=120s")


def test_ac_1_small_broker_is_ready_and_carries_messages(environment, requester):
    """AC-1: a small broker is ready within 3 minutes, its Secret has bootstrapServers, and a
    message published to its topic is consumed back."""
    name = e2e.unique("mb")
    outcome = requester.request(KIND, PLURAL, environment, name, {"size": "small", "topics": "acceptance"})
    assert outcome.status == "created", outcome.reason
    try:
        e2e.wait_for(f"message broker {name} to be ready", lambda: ready(environment, name), timeout=180)
        conn = connection(environment, name)
        assert conn is not None and conn["bootstrapServers"].endswith(":9092")
        result = kafka(environment, conn["bootstrapServers"], (
            'echo hello-from-ac-1 | /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server "$BOOTSTRAP" '
            '--topic acceptance && /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server "$BOOTSTRAP" '
            '--topic acceptance --from-beginning --max-messages 1 --timeout-ms 20000'))
        assert result.returncode == 0, result.stderr
        assert "hello-from-ac-1" in result.stdout
    finally:
        delete(environment, name)


def test_ac_2_agent_needs_approval_for_a_medium_broker(environment, agent):
    """AC-2: an agent asking for a medium broker gets a human approval request, and nothing is created."""
    name = e2e.unique("mb")
    outcome = agent.request(KIND, PLURAL, environment, name, {"size": "medium"})
    assert outcome.status == "pending_approval", outcome.raw
    assert "Human approval required" in outcome.reason
    assert e2e.get(RESOURCE, name, environment) is None


def test_ac_3_rejected_outside_an_environment(human):
    """AC-3: a broker outside an ephemeral environment is rejected with the rule explained."""
    outcome = human.request(KIND, PLURAL, "default", e2e.unique("mb"), {"size": "small"})
    assert outcome.status == "denied"
    assert "[GR-1]" in outcome.reason and "ephemeral environments" in outcome.reason


def test_ac_4_second_broker_is_over_the_limit(environment, human):
    """AC-4: an environment with a broker rejects a second one, explaining the limit."""
    name = e2e.unique("mb")
    try:
        outcome = human.request(KIND, PLURAL, environment, name, {"size": "small"})
        assert outcome.status == "created", outcome.reason
        outcome = human.request(KIND, PLURAL, environment, e2e.unique("mb"), {"size": "small"})
        assert outcome.status == "denied"
        assert "[GR-2]" in outcome.reason and "limit" in outcome.reason
    finally:
        delete(environment, name)


def test_ac_5_topics_exist_with_the_retention_asked(environment, human):
    """AC-5: every topic of the request exists, with the retention asked."""
    name = e2e.unique("mb")
    outcome = human.request(KIND, PLURAL, environment, name,
                            {"size": "small", "topics": "order-paid,shipment-dispatched", "retentionHours": 24})
    assert outcome.status == "created", outcome.reason
    try:
        e2e.wait_for(f"message broker {name} to be ready", lambda: ready(environment, name), timeout=180)
        conn = connection(environment, name)
        result = kafka(environment, conn["bootstrapServers"], (
            '/opt/kafka/bin/kafka-configs.sh --bootstrap-server "$BOOTSTRAP" --describe --entity-type topics '
            '--entity-name order-paid && /opt/kafka/bin/kafka-configs.sh --bootstrap-server "$BOOTSTRAP" '
            '--describe --entity-type topics --entity-name shipment-dispatched'))
        assert result.returncode == 0, result.stderr
        assert result.stdout.count("retention.ms=86400000") >= 2, result.stdout
    finally:
        delete(environment, name)


def test_ac_6_unreachable_from_another_environment(environment, human):
    """AC-6: a pod in another environment cannot connect to the broker."""
    name = e2e.unique("mb")
    other_name, other = e2e.environment()
    try:
        outcome = human.request(KIND, PLURAL, environment, name, {"size": "small", "topics": "acceptance"})
        assert outcome.status == "created", outcome.reason
        e2e.wait_for(f"message broker {name} to be ready", lambda: ready(environment, name), timeout=180)
        conn = connection(environment, name)
        script = '/opt/kafka/bin/kafka-topics.sh --bootstrap-server "$BOOTSTRAP" --list'
        assert kafka(environment, conn["bootstrapServers"], script).returncode == 0, \
            "the broker must work from its own environment"
        result = e2e.run_pod(other, IMAGE, ["sh", "-c", 'timeout 30 ' + script],
                             env={"BOOTSTRAP": conn["bootstrapServers"], "KAFKA_HEAP_OPTS": "-Xmx64m"}, timeout=120)
        assert result.returncode != 0, "a pod in another environment could connect"
    finally:
        delete(environment, name)
        e2e.delete_environment(other_name)


def test_ac_7_deleting_leaves_nothing_behind(environment, human):
    """AC-7: deleting the request deletes the broker, its storage and its Secret."""
    name = e2e.unique("mb")
    outcome = human.request(KIND, PLURAL, environment, name, {"size": "small"})
    assert outcome.status == "created", outcome.reason
    e2e.wait_for(f"message broker {name} to be ready", lambda: ready(environment, name), timeout=180)
    delete(environment, name)
    server = f"{name}-kafka"
    leftovers = [
        ("deployment", server), ("service", server), ("networkpolicy", server),
        ("persistentvolumeclaim", f"{server}-data"), ("secret", f"{name}-kafka-connection"),
    ]
    e2e.wait_for(
        "every part of the message broker to be deleted",
        lambda: all(e2e.get(kind, obj, environment) is None for kind, obj in leftovers),
        timeout=120,
    )
