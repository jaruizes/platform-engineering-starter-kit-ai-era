# Architecture

This service follows [backend v2 (hexagonal Spring)](/docs/default/component/engineering-standards/backend-spring-v2/architecture/).
Its rules are checked by ArchUnit on every build
(`src/test/java/**/architecture/ArchitectureTest.java`).

## Modules

| Module | What it does |
|---|---|
| `notices` | First functional module, with its `domain`, `business` and `infrastructure` packages. |

Package: `com.acme.shopnotifications`.

## Where it departs from the standard

Nothing yet. When the team decides to depart from a rule, write here which
one, why and until when.
