---
name: what-breaks-if
description: Use when someone asks what breaks (or who is affected) if a service, database or Kafka fails, what a business feature needs, or what could be failing when a feature or service gives errors. Answers from the platform's relation graph instead of reading repositories one by one.
---

# What breaks if X fails

The platform keeps a relation graph of everything in the catalog (every
repository's `catalog-info.yaml`): business features, services, APIs, events,
databases, message brokers and the teams that own them. It answers across
repositories, so do not reconstruct dependencies by reading code or
manifests: ask it, with the tools of the `platform` MCP server.

| Question | Tool |
|---|---|
| What breaks if X fails? Who do I call? | `what_breaks_if` with the piece (`shop-kafka`, `shop-orders-db`, `shop-inventory`) |
| What does feature or service X need? | `what_it_needs` (`Comprar`, `shop-orders`) |
| X gives errors: what could be failing? | `diagnose` with the feature or service; it checks the live state of the environment |
| Which piece does this (by meaning)? | `search_catalog` ("card payments", "stock") |

How to answer:

1. Lead with the business features: which go **down**, which are only
   **degraded** and which keep working. Then the affected pieces with the
   chain that explains each one (`path`), and the teams to call.
2. Keep the three levels apart, they are the point: `down` (it needs the
   piece synchronously), `degraded` (it keeps answering, with no new events
   or with its fallback) and `buffered` (it keeps working; its events wait in
   an outbox until the broker is back).
3. For a diagnosis, name the **likely cause** (down, and nothing it needs is
   down), its owner and its runbook, and say which failing pieces are only
   consequences. If the answer says there is no live data, say so: do not
   guess the state.
4. If a name is unknown, the tool suggests close ones; use one or ask.

The answers are only as good as the catalog. When a service changes how it
depends on another (a new call, a new event, a fallback), its
`catalog-info.yaml` must say so: `consumesApis`, `providesApis`, `dependsOn`,
and the annotations `platform.starterkit.dev/message-broker` (on an event),
`platform.starterkit.dev/publishing: outbox` and
`platform.starterkit.dev/optional-dependencies` (see
`platform/cognitive/relation-graph/README.md`).
