# Architecture

This service follows [backend v2 (hexagonal Spring)](/docs/default/component/engineering-standards/backend-spring-v2/architecture/).
Its rules are checked by ArchUnit on every build
(`src/test/java/**/architecture/ArchitectureTest.java`).

It is part of the demo shop (system `shop`): shop-web → shop-bff →
shop-orders → shop-inventory and shop-payments; shop-orders announces paid
orders on Kafka to shop-shipments and shop-notifications.

## Modules

| Module | What it does |
|---|---|
| `delivery` | Ships paid orders and announces it on shipment-dispatched. |

Package: `com.acme.shopshipments`.

## What it needs

- Its PostgreSQL `shop-shipments-db` (`deploy/database.yaml`).
- Kafka (consumes order-paid, publishes shipment-dispatched)

Every call to another service has short timeouts (2 s to connect, 5 s to
answer). When a dependency fails, the service answers `503` with a `chain`
that names the failing pieces down to the root cause (for example
`["shop-payments", "shop-payments-db"]`), and the services above add
themselves to it.

## Messaging (AAC-010, AAC-011)

Consumes [`order-paid`](http://localhost:3000/platform/shop-orders/src/branch/main/contracts/asyncapi.yaml)
(group `shop-shipments`) and ships each order once, then publishes
[`shipment-dispatched`](../contracts/asyncapi.yaml) through its own outbox,
in the same transaction as the shipment. Delivery is at least once and the
consumer is idempotent by `orderId`. If Kafka is down, paid orders wait in
shop-orders' outbox and are shipped when it is back.

## Where it departs from the standard

Nothing. When the team decides to depart from a rule, write here which one,
why and until when.
