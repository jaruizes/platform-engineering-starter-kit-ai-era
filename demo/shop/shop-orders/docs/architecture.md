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
| `checkout` | Places orders: reserves stock, charges the card, records the order and its order-paid event. |

Package: `com.acme.shoporders`.

## What it needs

- Its PostgreSQL `shop-orders-db` (`deploy/database.yaml`).
- shop-inventory (REST, reserve)
- shop-payments (REST, charge)
- Kafka (order-paid, through the outbox)

Every call to another service has short timeouts (2 s to connect, 5 s to
answer). When a dependency fails, the service answers `503` with a `chain`
that names the failing pieces down to the root cause (for example
`["shop-payments", "shop-payments-db"]`), and the services above add
themselves to it.

## Messaging (AAC-010, AAC-011)

Placing an order is synchronous (REST to shop-inventory and shop-payments)
because the customer waits for the answer. What happens after the payment is
not on that path, so it is asynchronous: shop-orders publishes
[`order-paid`](../contracts/asyncapi.yaml) on Kafka and shop-shipments and
shop-notifications consume it. Kafka is CONDITIONAL in the technology policy;
the concrete value here is that a shipping or notification outage, or a broker
outage, does not stop the shop from selling.

| | |
|---|---|
| Producer | shop-orders (outbox table `outbox`, relay `OutboxRelay` every 2 s) |
| Consumers | shop-shipments, shop-notifications |
| Contract | `contracts/asyncapi.yaml` (API `order-paid` in the catalog) |
| Delivery | At least once; consumers are idempotent by `orderId` |
| Ordering | Per order (key `orderId`) |
| Versioning | New fields are compatible; a breaking change is a new topic |
| Observability | `OutboxRelay` logs what it publishes and how many events wait |

The event is written to the outbox in the same transaction as the order
(`OrderBook`), so an order is never paid without its event, and a broker
outage only delays it (`platform.starterkit.dev/publishing: outbox` in
`catalog-info.yaml` tells the platform's relation graph so).

## Where it departs from the standard

Nothing. When the team decides to depart from a rule, write here which one,
why and until when.
