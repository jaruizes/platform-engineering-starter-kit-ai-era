# notifications-service

Emails and SMS to customers, from templates the business edits through its
API. Spring Boot 3.5 on Java 21.

    ./mvnw verify

It is a sample repository of the platform with known vulnerabilities in two
libraries pinned long ago (`commons-text` 1.9, `guava` 31.1-jre). Its
pipeline's supply chain gate finds them; then try the **vulnerability
remediation agent** (Self Service, `run_platform_agent` or
`platformctl agent run vulnerability-fix repository=notifications-service`),
and the **pull request review agent** on its pull request with the focus
`security`.
