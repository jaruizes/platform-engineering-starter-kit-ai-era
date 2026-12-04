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
| `notices` | Tells the customer about their orders (kept as notices; the demo sends no email). |

Package: `com.acme.shopnotifications`.

## What it needs

- Its PostgreSQL `shop-notifications-db` (`deploy/database.yaml`).
- Kafka (consumes order-paid and shipment-dispatched)

Every call to another service has short timeouts (2 s to connect, 5 s to
answer). When a dependency fails, the service answers `503` with a `chain`
that names the failing pieces down to the root cause (for example
`["shop-payments", "shop-payments-db"]`), and the services above add
themselves to it.

## Messaging (AAC-010, AAC-011)

Consumes [`order-paid`](http://localhost:3000/platform/shop-orders/src/branch/main/contracts/asyncapi.yaml)
and [`shipment-dispatched`](http://localhost:3000/platform/shop-shipments/src/branch/main/contracts/asyncapi.yaml)
(group `shop-notifications`) and keeps one notice per order and event
(unique `order_id`, `kind`), so a repeated event changes nothing. If Kafka
is down, notices arrive late, never lost.

## Where it departs from the standard

Nothing. When the team decides to depart from a rule, write here which one,
why and until when.
