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
| Database | PostgreSQL `${{ values.dbName }}`, created with the environment |
