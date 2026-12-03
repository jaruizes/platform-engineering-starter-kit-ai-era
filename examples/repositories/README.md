# Sample repositories for the platform agents

`make up` publishes these folders as repositories of the `platform`
organization in the Git server (team `checkout`), so the
[platform agents](../../platform/capabilities/agents) have something to work on:

| Repository | What it is | Try |
|---|---|---|
| [legacy-orders-service](legacy-orders-service) | Spring Boot 2.7 on Java 11: `javax.*`, `WebSecurityConfigurerAdapter`, springfox, JUnit 4, old libraries. Builds and passes its tests | **Version upgrade agent**: it opens a pull request; then the **pull request review agent** on that pull request |
| [notifications-service](notifications-service) | Spring Boot 3.5 with two libraries pinned long ago (`commons-text` 1.9, Text4Shell; `guava` 31.1-jre). Its pipeline's supply chain gate blocks it | **Vulnerability remediation agent**: a pull request with each CVE and its fix; then the **pull request review agent** with focus `security` |
| [shipments-service](shipments-service) | Spring Boot 3.5: a REST API and Kafka events (publishes two, consumes one), with no documentation | **API documentation agent**: a pull request with OpenAPI, AsyncAPI, a guide and the catalog entries |

Every one has the same pipeline (`.gitea/workflows/ci.yaml`): build and
tests, then the SBOM (CycloneDX) and its scan (Trivy) with the supply chain
gate of [`platform/capabilities/quality/supply-chain`](../../platform/capabilities/quality/supply-chain).
On main it publishes the evidence on the branch `platform-supply-chain-evidence`;
on a pull request it says which vulnerabilities the change fixes or adds.

To put them back as they were (after a demo):

```bash
platform/capabilities/delivery/git-server/seed-sample-repos.sh --reset
```
