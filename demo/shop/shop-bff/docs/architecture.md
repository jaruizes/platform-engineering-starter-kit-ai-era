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
| `storefront` | What the web needs, composed from the shop's services. No database. |

Package: `com.acme.shopbff`.

## What it needs

- shop-inventory (products)
- shop-orders (checkout, orders)
- shop-shipments (tracking)
- shop-notifications (notices)

Every call to another service has short timeouts (2 s to connect, 5 s to
answer). When a dependency fails, the service answers `503` with a `chain`
that names the failing pieces down to the root cause (for example
`["shop-payments", "shop-payments-db"]`), and the services above add
themselves to it.

## Where it departs from the standard

Nothing. When the team decides to depart from a rule, write here which one,
why and until when.
