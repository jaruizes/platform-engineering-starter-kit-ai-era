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
| `stock` | Products for sale and their units; reserves the units of an order, all lines or none. |

Package: `com.acme.shopinventory`.

## What it needs

- Its PostgreSQL `shop-inventory-db` (`deploy/database.yaml`).
- Nothing: it only uses its own database.

Every call to another service has short timeouts (2 s to connect, 5 s to
answer). When a dependency fails, the service answers `503` with a `chain`
that names the failing pieces down to the root cause (for example
`["shop-payments", "shop-payments-db"]`), and the services above add
themselves to it.

## Where it departs from the standard

Nothing. When the team decides to depart from a rule, write here which one,
why and until when.
