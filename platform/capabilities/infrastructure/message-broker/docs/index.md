# Message broker (Kafka)

A Kafka for the services of an environment, ready in a couple of minutes,
with the topics they use already created. Services that publish and consume
events (a paid order, a shipment) get its address with one line.

!!! note "Experimental"
    This capability is in the `experimental` stage: it works and is
    supported during business hours, but it may still change.

## When to use it

Use it when services exchange events and you need to test them together in
an environment. Kafka is CONDITIONAL in the technology policy: use it only
when asynchronous decoupling gives concrete value (a consumer that can be
down without stopping the publisher, several consumers of the same fact).
Do not use it for production data: it lives and dies with its environment.

## How to request it

=== "Portal"

    In the developer portal, **Self Service → Message broker (Kafka)**. Choose
    the environment, a name, the size, the topics and their retention.

=== "kubectl / GitOps"

    ```yaml
    apiVersion: platform.starterkit.dev/v1alpha1
    kind: MessageBroker
    metadata:
      name: shop
      namespace: env-shop               # your environment
    spec:
      size: small                       # small (default) or medium
      topics: order-paid,shipment-dispatched
      retentionHours: 72                # 1 to 168 (default 72)
    ```

=== "AI agent"

    Ask your agent, for example *"I need Kafka for the orders and shipments
    services in my environment"*. It uses `request_capability` in the platform
    MCP server.

| Parameter | Values | Default | |
|---|---|---|---|
| `size` | `small`, `medium` | `small` | Capacity. Medium has more memory and storage, and costs more. |
| `topics` | comma-separated names | none | Topics to create. Kafka does not create topics on first use here. |
| `retentionHours` | 1 to 168 | 72 | How long the topics keep their messages. |

## What you get

- A Secret `<name>-kafka-connection` with `bootstrapServers`.
- A Spring service created with the Golden Path gets it with
  `messageBroker: <name>` in its `SpringService` (`deploy/spring-service.yaml`):
  `KAFKA_BOOTSTRAP_SERVERS` and `SPRING_KAFKA_BOOTSTRAP_SERVERS`.
- In the resource status: `bootstrapServers`, `secretName` and the estimated
  cost per day.

```bash
kubectl -n env-shop get mb
```

## Guardrails

| | Rule | |
|---|---|---|
| GR-1 | Message brokers can only be created in ephemeral environments (`env-*` namespaces). | Everyone |
| GR-2 | Each environment can have at most 1 message broker; its services share it. | Everyone |
| GR-3 | Agents can only create small message brokers on their own; medium needs human approval. | Agents |

Estimated cost per day: small 0.80 EUR, medium 2.50 EUR.

The broker only accepts connections from pods in the same environment.

## Lifecycle

- It lives as long as its environment and is deleted with it.
- Deleting the request deletes the broker and its messages.
- To add topics or change the retention, change `topics` or
  `retentionHours`: the broker restarts and applies them, keeping its data.

## What breaks if it fails

Declare every event as an `API` of type `asyncapi` in the `catalog-info.yaml`
of its publisher, with the annotation
`platform.starterkit.dev/message-broker: resource:default/<broker>`, and its
consumers in `consumesApis`. The platform's relation graph then answers what
breaks if the broker fails (`platformctl impact <broker>`, the MCP tool
`what_breaks_if`, the card on the entity page): consumers get no new events,
and a publisher with an outbox (`platform.starterkit.dev/publishing: outbox`)
keeps working while its events wait.

## How it is built

Apache Kafka 4 in KRaft mode (one node that is broker and controller, no
ZooKeeper and no operator) in the environment, with persistent storage. A
second container in the same pod creates the topics with their retention;
the broker is ready when they exist. On AWS it will be Amazon MSK
Serverless (not built yet).
