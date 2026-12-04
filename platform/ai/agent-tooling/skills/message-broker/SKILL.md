---
name: message-broker
description: Use when a service publishes or consumes events (Kafka) and needs a message broker in an environment, for example to test a change. Requests it through the platform instead of running Kafka by hand.
---

# Message broker (Kafka)

The platform offers Kafka as a capability (`MessageBroker`). Use it instead
of writing a Deployment, a Helm chart or a docker-compose file for Kafka.

1. You need an environment first. If the user has none, request one with
   `request_environment` in the `platform` MCP server.
2. One broker per environment: its services share it. Check first with
   `get_capability_request` (or ask the user) whether the environment already
   has one; if it does, use it.
3. Call `request_capability` with `capability: MessageBroker`, the
   environment, a name (for example `shop`) and
   `parameters: {"size": "small", "topics": "order-paid,shipment-dispatched", "retentionHours": 72}`.
   Topics are not created on first use: list every topic the services use.
4. Ask for `small` unless the user says why they need more. Medium needs a
   person to approve it: if you get `pending_approval`, tell the user and give
   them the approval id.
5. When it is ready (`get_capability_request`), a Spring service gets its
   address with `messageBroker: <name>` in its `SpringService`
   (`deploy/spring-service.yaml`): the platform sets `KAFKA_BOOTSTRAP_SERVERS`
   and `SPRING_KAFKA_BOOTSTRAP_SERVERS`. Other workloads read
   `bootstrapServers` from the Secret `<name>-kafka-connection`.

Follow the engineering standards for events: Kafka is CONDITIONAL in the
technology policy (only when asynchronous decoupling gives concrete value),
publishers write their events to an outbox in the same transaction, and every
event has its AsyncAPI contract in `contracts/asyncapi.yaml` and an `API` of
type `asyncapi` in `catalog-info.yaml` with the annotation
`platform.starterkit.dev/message-broker`, so the platform's relation graph
knows what breaks if the broker fails.

Do not use it for production data: it lives and dies with the environment,
and messages last only as long as their retention.
