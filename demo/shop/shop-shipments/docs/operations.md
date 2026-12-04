# Operations

## Build and test

```bash
./mvnw verify   # unit tests, architecture rules (ArchUnit) and integration tests
```

Integration tests start PostgreSQL with Testcontainers, so Docker must be running.

## Delivery

Every push to `main` runs `.gitea/workflows/deliver.yaml`: tests,
architecture rules, the quality gate, SonarQube, the SBOM and its
vulnerability scan (supply chain gate), and then the image. The pipeline
writes the image into `deploy/` and Argo CD applies it to the environment.
The gates are described in [quality governance](/docs/default/component/engineering-standards/common/quality-governance/).

## Runtime

| What | Where |
|---|---|
| Health (liveness and readiness probes) | `/actuator/health` |
| Information | `/actuator/info` |
| OpenAPI | `/v3/api-docs` |
| Logs | Structured (ECS JSON) on the console |
| Database | PostgreSQL `shop_shipments`, created with the environment |

## If it fails

**What breaks.** New orders are paid but not shipped until it is back (order-paid waits in Kafka). Tracking shows the order without its shipment (Seguir mi envío is degraded) and nobody gets the 'on its way' notice (Recibir avisos is degraded).

**How it shows.** `/api/orders/{id}/tracking` of the BFF answers with `unavailable: [shop-shipments, ...]`.

Ask the platform, from any channel, before guessing:

```bash
platformctl impact shop-shipments          # what breaks if it fails, and who to call
platformctl diagnose <feature>  # for example comprar: which piece is failing now
```

The same questions work from Claude Code (MCP tools `what_breaks_if` and
`diagnose`) and on its page in the portal ("What breaks if this fails").

**Recover.** Look at its pods and logs (`get_service_status` of the platform
MCP server, or `kubectl -n env-shop logs deploy/shop-shipments`). If it is its database, check `shop-shipments-db-postgres` in the same namespace.
In the demo, `make shop-fix PIECE=shop-shipments` brings it back.
