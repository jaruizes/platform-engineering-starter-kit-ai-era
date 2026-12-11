# Current state: what works today

What the kit does today, from reading the code (not the target design). What is still missing is in the [roadmap](roadmap.md).

## The core idea, implemented

One **platform API** (Python, [`platform/capabilities/api`](../platform/capabilities/api)) owns every capability and authorizes every request. Three channels sit on top of it and hold no capability logic:

| Channel | For | Where |
|---|---|---|
| Developer portal (Backstage, custom plugins) | People who want to discover and click | [`platform/access/portal`](../platform/access/portal) |
| `platformctl` CLI | People and scripts on the terminal | [`platform/access/cli`](../platform/access/cli) |
| Platform MCP server (24 tools) | AI agents | [`platform/access/mcp`](../platform/access/mcp) |

The portal also exposes a read-only **portal MCP server** (Backstage MCP actions) so agents get context (catalog, standards) without acting.

Identity comes from **Keycloak**: people, teams, and agents acting for a person. Every request is checked twice: the platform API authorizes it (team scope on reads and writes, approver role and four eyes for approvals), and **Kyverno** checks again whatever reaches Kubernetes. With `PORTAL=false` everything keeps working without a UI.

```mermaid
flowchart LR
  person["Person"] --> portal["Portal"]
  person --> cli["platformctl"]
  agent["AI agent"] --> mcp["Platform MCP server"]
  portal & cli & mcp -->|"Keycloak token"| api["Platform API<br/>authorizes"]
  api --> k8s["Kubernetes API"]
  k8s --> kyverno["Kyverno<br/>checks again"]
```

## Capabilities available

| Area | What exists | Channels |
|---|---|---|
| **Golden Paths (code)** | Spring service (hexagonal, backend v2); Angular application with an optional `/api/` proxy to a Spring service; API-to-MCP adapter (read-only, allowlisted GET operations, deployed as a private Deployment + ClusterIP Service) | Portal · CLI · MCP |
| **Ephemeral environments** | A namespace with quota, limits, team RBAC, time to live and an estimated daily cost per size (small, medium, large) | Portal · CLI · MCP |
| **Infrastructure capabilities** | PostgreSQL database and Kafka message broker (one KRaft node), both in-cluster, each built from a `capability.yaml` definition with its guardrails, tests and traceability matrix | Portal · CLI · MCP |
| **Capability proposals** | A portal form built from the [definition schema](../platform/capabilities/schema/capability-definition.schema.json) opens a pull request in the platform repository; the [build-platform-capability skill](../platform/ai/agent-tooling/skills/build-platform-capability/SKILL.md) generates the XRD, composition, policies and tests; `make capability NAME=<name>` writes `TRACEABILITY.md` | Portal · CLI · MCP |
| **Guardrails** | Kyverno policies for RBAC, requester identity, cost (budget of active environments per team, TTL), agents (small environments only, `env-*` namespaces only, no self-approval), team membership, audit trail and approval replay, each with policy tests | All |
| **Human approvals** | Requests agents cannot make alone wait for an approver of the team, with four eyes | Portal · CLI |
| **Delivery** | Gitea with Gitea Actions (Jib for Spring), images in ECR, Argo CD ApplicationSet delivering repositories into `env-*` namespaces | Automatic |
| **Quality gate** | JUnit, ArchUnit, JaCoCo and SonarQube before the image is published, with a versioned profile per architecture and commit-linked findings | Portal · CLI · MCP (read) |
| **Supply chain** | SBOM (CycloneDX) and vulnerability scan (Trivy) in every pipeline, blocking critical vulnerabilities with a fix; "which services use this library" | Portal · CLI · MCP |
| **Engineering standards** | One versioned source per architecture (Spring v1 and v2, Angular v1, React v1) served as TechDocs, MCP tools and `AGENTS.md`; each service declares its architecture with a label | Portal · MCP |
| **Relation graph** | The catalog as a graph in FalkorDB: what breaks if X fails, what X needs, diagnosis with live state, semantic search | Portal · CLI · MCP · assistant |
| **Platform agents** | Version upgrade, API documentation, vulnerability remediation, pull request review (with an OWASP Top 10 mode) and capability proposer; one Kubernetes Job per task, own Git accounts, no cluster access, ending in a pull request or review a person decides on | Portal · CLI · MCP |
| **Assistant** | `platformctl ask/chat`: the model runs in the platform (Anthropic API or Amazon Bedrock), the terminal never holds a model key | CLI |
| **Agent tooling** | 10 shared skills and one `AGENTS.md`, wired into Claude Code, Codex and Gemini CLI through symlinks | Agents |
| **Metrics** | A read-only console with approvals, estimated cost per team and AI-era counters, also in Prometheus format | Console |

The [demo](../demo/README.md) shows each of these capabilities in a short episode.

Shown in the portal as **coming soon** (the card only records the request): AI gateway, knowledge base, S3 bucket, search index, secrets vault, test agent and DevOps agent.

## Runtime and quality of the repository

- **Runs on AWS only**: `make up` creates a VPC, EKS, ECR and an HTTPS load balancer with OpenTofu, then installs the platform ([bootstrap](../bootstrap/aws/README.md)). About 0.55 USD per hour with the default four nodes.
- **CI** checks repository structure, about 250 Python unit tests, Backstage tests, capability definitions, policy tests and the OpenTofu configuration (with AWS mocked).
- **No broken relative links** in the Markdown documentation.

## Highlights

1. **A clear, distinctive message.** The same capability through three channels, one place that decides, and an identity nobody can forge. This is the core of platform engineering in the AI era, and the code follows it.
2. **Capabilities with a traceability matrix.** A person defines *what* (guardrails `GR-n`, acceptance criteria `AC-n`), an agent builds it, CI proves each criterion, and a person validates the matrix. It is the most original and most teachable part of the kit: it shows how a person keeps control of what an agent builds.
3. **Realism.** Several architectures coexist (a deprecated v1 and a current v2), and each service says which one it follows, so an agent gets the rules that apply instead of a mix. Very credible for organizations with history.
4. **A strong demo moment.** The demo shop (web, BFF, five services and Kafka) lets you break a piece live and ask the platform what breaks and why.
5. **Honesty.** What is not built yet is labeled "coming soon" in the portal, and demo-only shortcuts are documented as such.
