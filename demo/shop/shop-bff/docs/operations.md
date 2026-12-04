# Operations

## Build and test

```bash
./mvnw verify   # unit tests, architecture rules (ArchUnit) and integration tests
```

It has no database, so its integration test needs no Docker.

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
| Database | None: it composes the shop's services |

## If it fails

**What breaks.** The whole web stops working: every feature is down, although the services behind it are fine.

**How it shows.** The web cannot reach `/api`; the services answer when called directly.

Ask the platform, from any channel, before guessing:

```bash
platformctl impact shop-bff          # what breaks if it fails, and who to call
platformctl diagnose <feature>  # for example comprar: which piece is failing now
```

The same questions work from Claude Code (MCP tools `what_breaks_if` and
`diagnose`) and on its page in the portal ("What breaks if this fails").

**Recover.** Look at its pods and logs (`get_service_status` of the platform
MCP server, or `kubectl -n env-shop logs deploy/shop-bff`).
In the demo, `make shop-fix PIECE=shop-bff` brings it back.
