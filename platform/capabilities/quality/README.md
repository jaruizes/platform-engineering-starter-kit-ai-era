# Software quality and governance

Quality policy is versioned by architecture in `profiles/`. `backend-spring-v2.json` requires JUnit/Surefire, ArchUnit, JaCoCo evidence and SonarQube's server-side quality gate. `frontend-angular-v1.json` requires ESLint, feature boundary checks, Vitest tests, line and branch coverage, production build budgets, and SonarQube's server-side quality gate.

The service pipeline runs `./mvnw verify -DskipITs`, SonarQube analysis with `sonar.qualitygate.wait=true`, then `python3 .platform/quality/gate.py`. The gate sorts report inputs, evaluates the profile, and writes `.platform/quality/results.json` with the source commit SHA and scanner result. The workflow publishes this evidence to the service's `platform-quality-evidence` branch on pass and failure, so MCP and Backstage can report current findings. A failing check stops the workflow before an image is built or the GitOps manifest is changed. SonarQube starts with both `make up` and `make aws-up`; the runner receives an in-cluster URL and a scoped analysis token from a Kubernetes Secret.

To review Sonar manually, run `kubectl -n quality port-forward svc/sonarqube 9000:9000`, open <http://localhost:9000>, and retrieve the administrator password from `sonar-admin-auth` in `platform-system`. `make sonar-up` installs it and provisions credentials; `make sonar-down` removes its data and credentials so it can be cleanly reinitialized.

The Angular Golden Path copies the versioned profile and deterministic gate into each generated service. Its blocking checks run before image publication and GitOps updates. Coverage thresholds start at 70% of lines and 60% of branches; a service with no branches to cover satisfies the branch threshold. Sonar imports `coverage/lcov.info`. E2E/axe journeys, runtime CSP/header checks, OpenAPI client generation and the broader review-only standards are not claimed as automated checks yet.

Use `make demo-quality` to run the template’s ArchUnit check against an invalid dependency, confirm it fails, remove the violation, and confirm it passes.

## Supply chain: SBOM and known vulnerabilities

The Spring Golden Path and the sample repositories also run the supply chain gate, [`supply-chain/gate.py`](supply-chain/gate.py), after their tests:

1. **SBOM.** `cyclonedx-maven-plugin` writes what the service is made of, CycloneDX JSON (`target/bom.json`): every library with its version and package URL, without test dependencies.
2. **Scan.** `trivy sbom` looks up the known vulnerabilities of those libraries (`target/vulnerabilities.json`). Trivy is in the [runner image](../delivery/runner/Dockerfile), pinned to a version before the compromised 0.69.4 release and checked against its checksums.
3. **Gate.** The gate applies `.platform/supply-chain/policy.json` (by default, a `CRITICAL` vulnerability with a fixed version blocks), writes `.platform/supply-chain/results.json` with the commit, counts, findings and components, and prints a table in the job. On a pull request it compares with the evidence of main: it blocks only what the change adds, and lists what it fixes.
4. **Evidence.** On main, `results.json` and the SBOM (`sbom.cdx.json`) go to the branch `platform-supply-chain-evidence`. The platform API reads them for `GET /v1/services/{name}/supply-chain` and `GET /v1/components?name=` (which services of your teams use a library), as do MCP (`get_supply_chain_status`, `find_component`), `platformctl supply-chain` / `component`, the *Supply chain* card of each service in the portal and the [vulnerability remediation agent](../agents/vulnerability-fix).

The gate is deterministic (same inputs, same result) and each repository carries a copy of it; a test keeps the copies equal to this one. Not covered yet: the container image's OS packages (`trivy image`), Angular applications (`@cyclonedx/cyclonedx-npm`), signing the SBOM, and licenses.
