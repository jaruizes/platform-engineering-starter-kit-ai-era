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
| Database | PostgreSQL `shop_inventory`, created with the environment |

## If it fails

**What breaks.** The shop shows no products and nobody can buy (Comprar is down). Orders already paid are still shipped and notified.

**How it shows.** `curl /api/products` answers 503 with `chain` `[shop-inventory]`, or `[shop-inventory-db]` when it is its database.

Ask the platform, from any channel, before guessing:

```bash
platformctl impact shop-inventory          # what breaks if it fails, and who to call
platformctl diagnose <feature>  # for example comprar: which piece is failing now
```

The same questions work from Claude Code (MCP tools `what_breaks_if` and
`diagnose`) and on its page in the portal ("What breaks if this fails").

**Recover.** Look at its pods and logs (`get_service_status` of the platform
MCP server, or `kubectl -n env-shop logs deploy/shop-inventory`). If it is its database, check `shop-inventory-db-postgres` in the same namespace.
In the demo, `make shop-fix PIECE=shop-inventory` brings it back.
