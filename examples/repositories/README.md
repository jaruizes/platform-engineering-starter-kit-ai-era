# Sample repositories for the platform agents

`make up` publishes these folders as repositories of the `platform`
organization in the Git server (team `checkout`), so the
[platform agents](../../platform/capabilities/agents) have something to work on:

| Repository | What it is | Try |
|---|---|---|
| [legacy-orders-service](legacy-orders-service) | Spring Boot 2.7 on Java 11: `javax.*`, `WebSecurityConfigurerAdapter`, springfox, JUnit 4, old libraries. Builds and passes its tests | **Version upgrade agent**: it opens a pull request; then the **pull request review agent** on that pull request |
| [shipments-service](shipments-service) | Spring Boot 3.5: a REST API and Kafka events (publishes two, consumes one), with no documentation | **API documentation agent**: a pull request with OpenAPI, AsyncAPI, a guide and the catalog entries |

To put them back as they were (after a demo):

```bash
platform/capabilities/delivery/git-server/seed-sample-repos.sh --reset
```
