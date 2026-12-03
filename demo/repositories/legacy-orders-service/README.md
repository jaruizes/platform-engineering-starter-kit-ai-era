# legacy-orders-service

Orders of the online shop: a REST API to place and read orders.

It is a sample repository of the platform, on purpose out of date: Spring Boot
2.7 (out of support), Java 11, `javax.*`, `WebSecurityConfigurerAdapter`,
springfox, JUnit 4 and old libraries. Try the **Component Version Upgrader** on it
(Self Service, `run_platform_agent` or `platformctl agent run version-upgrade
repository=legacy-orders-service`): it opens a pull request that the pipeline
builds, and the **Pull Request Reviewer** can review.

```bash
./mvnw verify            # build and tests
./mvnw spring-boot:run   # http://localhost:8080/orders, Swagger UI at /swagger-ui/
```

Writing needs HTTP basic credentials (`shop` / `change-me`, see
`application.properties`).
