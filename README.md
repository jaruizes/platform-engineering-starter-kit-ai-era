# Platform Engineering Starter Kit: AI Era

> A Thinnest Viable Platform in a box, built to serve **developers and AI agents with the same capabilities**.

This is the second generation of the [Platform Engineering Starter Kit](https://github.com/jaruizes/platform-eng-starter-kit). The first version showed how a platform team can provide environments to development teams through a GitOps control plane (Argo CD + Crossplane). That idea is still valid, but the context has changed: developers are no longer the only consumers of the platform. AI agents now plan, write, test and operate software too, and they need the same thing developers need: governed self-service on Golden Paths, inside guardrails.

This kit turns that idea into something you can run.

> **Status: work in progress.** The local demo includes Spring service and Angular application Golden Paths, a developer portal (Backstage), the platform MCP server, guardrails for humans and agents, human approvals, AI-era metrics and a deterministic quality gate for Spring v2 services. The rest of this README describes the target design; the [roadmap](#roadmap) shows what is available.

---

## Why this kit

Code is cheap, complexity is not. With AI, more people and more agents produce more software, faster. Without a platform, every team and every agent solves infrastructure, security and delivery in its own way: nobody knows what was created, by whom, or how much it costs.

Platform Engineering is still the answer, but it has to evolve:

| Platform Engineering 1.0 | Platform Engineering in the AI era |
|---|---|
| Self-service for humans | Self-service for humans **and agents** |
| Golden Paths through a portal | Golden Paths through a portal, APIs **and MCP** |
| Developer Experience (DevEx) | DevEx **and Agent Experience (AgentEx)** |
| Guardrails for developers | Guardrails for humans and agents, **as code** |
| DORA and DevEx metrics | DORA, DevEx **and AI metrics** (governance, cost, value) |

The platform becomes an **engineering control plane**: one place that decides what each consumer (human or agent) can do, and how.

## Three ways to use it

| Use | What for |
|---|---|
| **Demo** | Show, in 15–20 minutes, a platform serving a developer and an AI agent through the same Golden Paths and guardrails |
| **Assessment** | Measure where an organization is (maturity, developer experience, delivery metrics, AI usage) before building anything |
| **Accelerator** | Fork it, adapt it to your context and use it as the starting point of your own platform |

---

## Architecture

```
 Consumers        Developers & product teams   ·   Operators & SRE   ·   AI agents
                         │                             │                    │
 Interfaces         Portal (Backstage)        CLI / Platform API      Platform MCP server
                         └─────────────────────────────┼────────────────────┘
 Engineering        Golden Paths · Policy as code · Identity (humans & agents)
 control plane      AI gateway (models, quotas, cost) · Context (catalog, docs, specs)
                                                      │
 Delivery &         Argo CD (GitOps) · Crossplane v2 (platform API) · OpenTofu (IaC)
 automation         CI pipelines · security scanning
                                                      │
 Runtime &          Kubernetes (local or Amazon EKS) · AWS managed services
 infrastructure     Observability (OpenTelemetry, Prometheus, Grafana) · Cost (OpenCost)
```

Every capability is exposed through **three interfaces** backed by the same Golden Path and the same policies:

- **Portal**, for humans who want to discover and click.
- **CLI / Platform API**, for automation and for humans who prefer the terminal. The API is the set of Crossplane composite resources.
- **Platform MCP server**, for agents. It exposes Golden Paths as tools (`request_environment`, `deploy_service`…), never raw infrastructure.

### The portal in the AI era

The portal (Backstage) is no longer only for people. It is where humans and agents get **context**, while actions always go through a Golden Path:

| | Humans | AI agents |
|---|---|---|
| **Context** | Catalog: who owns what, which environments exist, who asked for them (human or agent), who approved them, what they cost, live Kubernetes status | The same catalog, live status, search and team usage, as MCP tools ([Backstage MCP actions](https://backstage.io/docs/ai/mcp-actions)), read-only |
| **Action** | Software Templates, `platformctl` or the platform API, on top of the Golden Paths | The platform MCP server, signed in with Keycloak for a person: the agent has that person's teams and the agent guardrails apply |
| **Rules** | Guardrails as code (Kyverno) | The same guardrails, plus a catalog of AI resources: the rules agents follow, the skills that teach them to use the platform, and the MCP servers they can use |
| **Decisions** | Approve or reject what agents cannot do alone, signed in with their own identity | Never: agents cannot approve their own requests |

Every request is stamped with an identity the requester cannot forge, taken from a Keycloak token: which agent, on behalf of which person, and their teams. The platform API authorizes it first (team scope on reads and writes, approver role and four eyes for approvals) and Kyverno checks it again. People sign in to the portal with the same Keycloak, and the portal sends their token to the platform API: no channel decides on its own.

### Engineering standards, for humans and agents

Most organizations have documents that say how a service must be built: architecture, package structure, naming, approved technologies, testing. In the AI era they have three readers, and the kit gives each one a way in, from a single source of truth ([`platform/cognitive/knowledge/standards/`](platform/cognitive/knowledge/standards), an example taken from [My-FinAI-Manager](https://github.com/jaruizes/My-FinAI-Manager/tree/main/reference/engineering)):

| | Humans | AI agents |
|---|---|---|
| **Read** | TechDocs in the portal (*Engineering standards*), one section per architecture and version | `platform.get-standards-for-entity` (which architecture and version a service follows, and what to read), `platform.get-engineering-standard` and `platform.search-engineering-standards` (filtered by architecture) in the portal MCP server, and an `AiResource` per architecture in the catalog |
| **Self Service** | The **Spring service** and **Angular application** templates: repositories that follow their architecture standards from the first commit | `create_service` and `create_angular_app` in the platform MCP server run the same templates; the [spring-service](platform/ai/agent-tooling/skills/spring-service/SKILL.md) and [angular-app](platform/ai/agent-tooling/skills/angular-app/SKILL.md) skills explain their paths |
| **Change** | The repository's README | The repository's `AGENTS.md` (and `CLAUDE.md`), with the essentials and links to the full documents |
| **Check** | `./mvnw verify` for Spring, `npm test && npm run build` for Angular | The same project checks run in CI before the image is published and GitOps is updated |

Nobody has to remember the rules: the ones that can be checked are checked, the same way for human and AI-written code.

Several architectures coexist, as in any organization with some history: **backend v2** (hexagonal Spring, for new services), **backend v1** (layered Spring, deprecated but still used by older services), **Angular v1** (internal back-office) and **React v1** (customer-facing web). Each service declares its own with the label `platform.starterkit.dev/architecture` ([`platform/cognitive/knowledge/standards/architectures.yaml`](platform/cognitive/knowledge/standards/architectures.yaml)), so an agent changing the old orders API gets the v1 rules and one building a new service gets v2, instead of a mix of similar-looking rules from both.

![Spring service template in the portal](docs/portal-spring-template.png)

### Platform capabilities, defined by people and built by agents

New capabilities (a database, a cache, a queue) are not hand-written by the platform team any more. A person describes **what** the platform needs in a capability definition, an agent builds it, CI proves it does what the definition says, and a person validates it ([`platform/capabilities/`](platform/capabilities)):

1. **Define.** In the portal, *Self Service → New platform capability* is a form built from the [definition schema](platform/capabilities/schema/capability-definition.schema.json): purpose, interface, guardrails (`GR-n`, for everyone or only for agents), cost and acceptance criteria (`AC-n`, as a person, as an agent or both). It opens a pull request in the platform repository with `platform/capabilities/infrastructure/<name>/capability.yaml`, and the proposal appears in the catalog.
2. **Build.** An agent, with the [build-platform-capability skill](platform/ai/agent-tooling/skills/build-platform-capability/SKILL.md), generates everything from that file: Crossplane XRD and composition, Kyverno policies with their tests, an acceptance test per criterion, examples, docs and a skill for agents that will use it. It never changes the definition; when something is unclear, it asks in the pull request.
3. **Check.** `make capability NAME=<name>` (and CI) validates the definition and the generated files, renders the examples, runs the policy tests and runs the acceptance tests in the local platform, as a person and as an agent. It writes `TRACEABILITY.md`: each criterion and guardrail, the test that proves it and its result.
4. **Validate.** A person on the platform team reviews the traceability matrix and merges. The capability appears on its own in the portal (catalog entry, docs and request form) and in the platform MCP server (`request_capability`), with its guardrails enforced for both.

Changing a capability works the same way: a new version of its definition, validated by a person. The first one is a [PostgreSQL database](platform/capabilities/infrastructure/postgres-database/capability.yaml).

### Technology choices

The kit is opinionated so it works out of the box, and modular so each piece can be replaced.

| Concern | Default | Why |
|---|---|---|
| Platform API | **Crossplane v2** (namespaced composite resources, composition functions) | The platform as a Kubernetes-style API: declarative, versioned and consumable by humans, pipelines and agents alike |
| Infrastructure as code | **OpenTofu** | Bootstraps the foundation (network, control plane cluster, identity) and can run inside compositions for modules teams already have in Terraform/OpenTofu |
| GitOps | **Argo CD** | Everything the platform provides is in Git and kept in sync |
| Portal | **Backstage** | Catalog, templates, AI resources (rules, skills, MCP servers) and MCP actions for agents |
| Policy as code | **Kyverno** | One policy catalog for humans and agents |
| Identity | **Keycloak** | Human users and non-human identities for agents, acting on behalf of a team |
| AI gateway | **LiteLLM** | Allowed models, quotas and cost per team |
| Observability | **OpenTelemetry, Prometheus, Grafana, OpenCost** | Includes traces of agent actions and cost per team |
| Cloud | **AWS** (Amazon EKS, RDS, IAM) | First supported cloud. Other clouds are planned as overlays |

#### How Crossplane v2 and OpenTofu work together

- **OpenTofu builds the foundation** that exists once per organization or environment: VPC, the control plane EKS cluster, IAM roles and EKS Pod Identity so no long-lived credentials are ever passed around.
- **Crossplane v2 is the platform API** that teams and agents consume: environments, services, databases. Compositions use native AWS providers and, where it makes sense, the OpenTofu provider to reuse existing modules.
- **Argo CD keeps both in sync with Git**, so every change to the platform and every request from a team is versioned and auditable.

---

## Golden Paths

| Golden Path | What you get | Interfaces |
|---|---|---|
| **New service** | Repository from a template (Java/Spring Boot, Node.js, Python), CI pipeline, deployment through GitOps, observability and catalog entry | Portal · CLI · MCP |
| **Angular frontend** | Angular repository, frontend test/build pipeline, static image, Crossplane `App` resource and Kubernetes Deployment/Service; optional `/api/` proxy to a SpringService in the same environment | Portal · MCP |
| **Ephemeral environment** | An isolated environment (vcluster or namespace) to test a change, with a time to live and a cost budget | Portal · CLI · MCP |
| **Database** | A PostgreSQL database (in-cluster locally, Amazon RDS on AWS) with credentials delivered as secrets. The first [platform capability](platform/capabilities/infrastructure/postgres-database) built by an agent from its definition | Portal · CLI · MCP |
| **Agent-ready repository** | A repository prepared to work with coding agents: `AGENTS.md`, MCP configuration and verification checks in CI | Portal · CLI |
| **LLM-powered service** | A service that consumes models through the AI gateway, with basic evaluation in CI | Portal · CLI |
| **Supply chain** | Every pipeline builds the SBOM of the service (CycloneDX), scans it for known vulnerabilities (Trivy) and blocks critical ones with a fix; the evidence of each commit answers "what is this service made of" and "which services use this library" ([supply chain gate](platform/capabilities/quality/supply-chain)) | Portal · CLI · MCP |
| **Message broker** | A Kafka (KRaft, one node) for an environment, with the topics and retention asked; Spring services get its address with one field (`messageBroker`). A [platform capability](platform/capabilities/infrastructure/message-broker) with guardrails for people and agents | Portal · CLI · MCP |
| **Platform agents** | Agents the platform runs on a team's repository, with their own identity and guardrails: [version upgrade, API documentation, vulnerability remediation and pull request review](platform/capabilities/agents), each ending in a pull request or a review that a person decides on. Sample repositories to try them on are published in the Git server | Portal · CLI · MCP |

Optional modules (Redis, Vault…) can be enabled on top.

---

## The demo: "I need an environment to test this change"

![AI Platform page in the portal](docs/portal-ai-platform.png)

The demo shows a platform working as an engineering control plane, in three acts.

1. **The developer.** A developer asks for an environment and deploys a service through the Golden Paths in the portal, describing *what* they need, not *how*. *Golden Paths, not golden cages.*
2. **The agent.** From an MCP client, a coding agent asks the platform for an environment to test a change:
   1. **Request:** the agent reads context from the portal (who owns the service, how many environments its team has) and calls the platform MCP server.
   2. **Identify:** the platform knows which agent is asking, on behalf of which team and with which permissions.
   3. **Golden Path:** the request is resolved with the approved template, not with ad-hoc infrastructure.
   4. **Guardrails:** policies check cost, security and data rules. A second, oversized request is stopped and sent to a human, who approves it in the portal.
   5. **Observe:** every action is traced, measured and charged to the team's budget.
3. **The dashboard.** What was created, by whom (human or agent, for which team), how much it costs, and how delivery, developer experience and AI metrics are evolving, in the portal's AI Platform page and catalog.

*Autonomy for agents, control for the organization.*

The full script, with what to say in each act, is in [demo/guides/platform-tour.md](demo/guides/platform-tour.md); everything the demo uses (guides, specs, data, sample repositories, users) is in [`demo/`](demo/README.md).

---

## Maturity levels

The kit is organized in modules that follow four maturity levels. Each one can be used on its own.

| Level | When | What the kit provides |
|---|---|---|
| **01 · Assess** | The maturity level is low or unknown | Pulse check across five dimensions, developer experience survey, scripts to baseline delivery metrics from your Git and CI, AI usage inventory, report and roadmap templates |
| **02 · Build** | You have started, but need to get the platform off the ground | Control plane, portal, the first Golden Paths, basic policies, scorecards and the DORA + DevEx dashboard |
| **03 · Optimize** | The platform is running, but not delivering all its value yet, and it is not ready for AI | Platform MCP server, identity and guardrails for agents, human-in-the-loop approvals, AI gateway, agent-ready Golden Paths and AI metrics |
| **04 · Run** | The platform is live and has to be operated as a product | Platform SLOs, runbooks, automated upgrades, tests for compositions and policies, and the platform team playbook |

---

## Metrics

Platform Engineering 1.0 metrics are still valid. The AI era adds a new question: is the work of agents governed and creating value?

| Delivery (DORA) | Developer experience | AI & agents |
|---|---|---|
| Lead time for changes | Onboarding time to first deploy | AI-generated changes that pass guardrails the first time |
| Deployment frequency | Self-service ratio (requests without tickets) | Policy violations caught before production |
| Change failure rate | Developer satisfaction (platform NPS) | AI spend per team and cost per agent task |
| Time to restore service | Platform adoption by team | Share of agent actions going through the platform |

Measure the baseline before building anything: without it, there is no business case.

---

## Repository structure

The repository is organized by logical platform architecture. See [architecture and responsibilities](docs/architecture.md).

```text
platform/
  access/                     # Channels (Backstage portal, MCP servers, platformctl CLI) and identity (Keycloak)
  capabilities/
    api/                      # Platform API: every capability, authenticated and authorized
    golden-paths/             # Spring and Angular templates
    infrastructure/           # Ephemeral environments, PostgreSQL, Kafka
    delivery/                 # Gitea / Argo CD
    quality/                  # Engineering gates and SonarQube
  ai/agent-tooling/           # Skills, instructions, client adapters
  cognitive/knowledge/        # Shared engineering standards
  cognitive/relation-graph/   # What breaks if X fails: the catalog as a graph (FalkorDB)
  governance/policies/        # Kyverno / identity stamping
  integrations/crossplane/    # Crossplane control plane

deploy/                       # Local / AWS / shared installer
demo/                         # Everything to show: guides, specs, data, sample repositories, users
```

The cognitive layer contains versioned standards and the [relation graph](platform/cognitive/relation-graph): every repository's catalog entry becomes one graph in FalkorDB, so the platform answers "what breaks if X fails", "what does this feature need" and "what could be failing" from the CLI, MCP, the assistant and the portal ([demo](demo/guides/what-breaks-if.md)). RAG over documents and ontologies remain roadmap capabilities. Agent runtime, model gateway, observability and FinOps are similarly roadmap where not implemented.

## Retail Sales Insights — product specs + reproducible Zero-UI demo

This example separates **WHAT** (product requirements and acceptance criteria) from
**HOW** (platform discovery, agent tooling and demonstrator operations).

- [Spec 01 — Sales dashboard and business API](demo/specs/retail-sales-insights-01-app.md):
  what to build, business rules and measurable **visual design** requirements
  (KPI cards, professional typography, responsive layouts, empty/error states).
- [Spec 02 — Conversational access, Zero-UI](demo/specs/retail-sales-insights-02-zero-ui.md):
  what the existing service must enable through natural-language queries, without
  prescribing MCP tools, Python or deployment steps.
- [Demo entry point](demo/guides/retail-sales-insights.md) and
  [presenter's technical runbook](demo/guides/retail-sales-insights-runbook.md):
  where the platform-specific instructions, MCP tool names and port-forward
  verification commands live. **Do not pass the runbook as the functional spec.**
- [Deterministic SQL/CSV data + expected metrics](demo/data/README.md)
  and [API-to-MCP Golden Path](platform/capabilities/golden-paths/api-mcp-adapter/README.md).

The agent should discover and consume the platform through its connected MCP,
skills and engineering standards, rather than following an explicit tool-by-tool
recipe in the product spec. The example repositories for the backend and web
application are created by executing Spec 01; they are not predeployed here. The follow-on Spec 02 generates a **remote MCP Deployment + ClusterIP Service** in the same ephemeral namespace as the backend; Gitea Actions builds the image and Argo CD deploys it.

**Bring your own Claude Code:** the presenter or an authorized attendee
can use the same remote MCP from **any working directory**. Each person opens
their **own** `kubectl -n env-retail-demo port-forward svc/retail-sales-mcp
18081:8080` and registers it in their Claude Code account via
`claude mcp add --scope user --transport http retail-sales
http://127.0.0.1:18081/mcp`. An attendee on another computer needs their
own Kubernetes/AWS identity and access to the cluster API (not the presenter's
localhost). Read the [presenter's runbook](demo/guides/retail-sales-insights-runbook.md)
and [Golden Path guide](platform/capabilities/golden-paths/api-mcp-adapter/README.md)
before the demo.

> **Already generated Retail apps:** changing the specs or Golden Paths does not
> retroactively style or update an existing application. Ask the agent to bring
> the generated dashboard into compliance with the new Spec 01 visual acceptance
> criteria, preserving its functional behavior. For framework and CI defects see
> the [Golden Path troubleshooting guide](docs/golden-path-troubleshooting.md).

## Getting started

### Prerequisites

- Docker, [`k3d`](https://k3d.io/) 5.8+, `kubectl`, `helm` and `make`
- About 4 CPUs and 8 GB of memory for Docker. The first `make up` builds the portal image, which takes several minutes

### Run it locally

```bash
make up              # k3d cluster + Crossplane v2 + Kyverno + Golden Paths + MCP server + console + portal
make demo-developer  # act 1: a developer gets an environment and deploys a service
make demo-agent      # act 2 without an AI agent: a scripted agent uses the MCP server
make demo-reset      # back to a clean state before the next demo
make down            # remove everything
```

| What | Where |
|---|---|
| Developer portal (Backstage) | <http://localhost:7007> |
| Platform console (dashboard, read-only) | <http://localhost:8080> |
| Platform MCP server, for agents (actions, OAuth sign-in) | `http://localhost:8081/mcp` |
| Platform API, for the portal, the MCP server and [`platformctl`](platform/access/cli/README.md) | `http://localhost:8083` (Keycloak tokens: `platformctl.py login`) |
| Identity (Keycloak): people, teams and agents | <http://localhost:8180> (ten sample people in four teams, password `demo`, `make info` lists them: [users and teams](demo/users-and-teams.md); [details](platform/access/identity/README.md)) |
| Portal MCP server, for agents (context, read-only) | `http://localhost:7007/api/mcp-actions/v1/context` |
| Git server with the repositories the Golden Paths create | <http://localhost:3000> (to sign in as `platform-admin`: `kubectl -n platform-system get secret gitea-admin -o jsonpath='{.data.password}' \| base64 -d`) |
| Metrics in Prometheus format | <http://localhost:8080/metrics> |

To connect a real agent, see [Claude Code, Codex and Gemini CLI setup](platform/ai/agent-tooling/README.md). Claude Code it reads [`.mcp.json`](.mcp.json) (the `platform` and `portal` servers) and the skills in [`platform/ai/agent-tooling/skills/`](platform/ai/agent-tooling/skills). Then follow [the demo script](demo/README.md).

`PORTAL=false make up` skips the portal (zero UI). Every capability keeps working through the MCP server and `platformctl`: the Golden Paths and capability proposals belong to the platform API, not to the portal.

To show the portal with the logo, title and texts of your company or a client, copy [`platform/access/portal/branding/`](platform/access/portal/branding), change it and run `BRANDING_DIR=<that folder> make up`. No code changes, and only the last layer of the portal image is rebuilt.

**Agents and people with identity.** People sign in to the portal and `platformctl` with Keycloak; agents sign in with Keycloak (OAuth) on behalf of a person. The platform API authorizes every operation, read or write, with that person's teams, and approvals with the approver role and four eyes; Kyverno checks it again for what reaches Kubernetes. See [identity and access](docs/identity-and-access.md).

> **Local demo only.** The sample people have the password `demo`, Keycloak runs in development mode (no sessions survive a restart), and agents reach the portal MCP server with a fixed token.

### Run it on AWS

The same platform on Amazon EKS, so the demo needs only a browser. Created for a demo and destroyed after it, with the AWS credentials in environment variables:

```bash
export AWS_ACCESS_KEY_ID=... AWS_SECRET_ACCESS_KEY=... AWS_REGION=eu-west-1
make aws-up          # OpenTofu: VPC, EKS, ECR and a load balancer with HTTPS; then the platform on EKS
make aws-down        # remove everything
```

Only your public IP can reach it. See [deploy/aws](deploy/aws/README.md) for the CA to trust, how to connect Claude Code, the cost (about 0.55 USD per hour while it is up) and what is still missing (a real login).

---

## Adapting it to your organization

1. Fork the repository.
2. Choose your overlays: cloud, Git provider and identity provider.
3. Keep the Golden Paths that fit your teams, remove the rest, and build one or two with a pilot team.
4. Enable the AI modules when the platform is already in use.
5. Treat the platform as a product: discover needs, measure, get feedback, iterate.

---

## Roadmap

- [x] **Demo MVP:** local setup, *new service* and *ephemeral environment* Golden Paths, platform MCP server, cost and human approval policies, first dashboard
- [x] **Portal:** Backstage with templates on top of the same Golden Paths, live catalog of what humans and agents created, approvals, AI resources and MCP actions for agents
- [x] **Engineering standards:** TechDocs and AI rules from one source, a Spring service template with ArchUnit checks and `AGENTS.md`, and `create_service` for agents
- [x] **Angular frontend Golden Path:** Angular template and skeleton, `App` Crossplane runtime, Kubernetes delivery with GitOps, and `create_angular_app` for agents with optional same-environment SpringService proxy
- [x] **Platform capabilities:** a definition schema, a portal form that proposes them as pull requests, an agent skill that builds them, checks with a traceability matrix, and a PostgreSQL database as the first one
- [x] **Delivery:** a pipeline per service (Gitea Actions, Jib) and GitOps with Argo CD, so an agent can implement a spec, deploy it and call it
- [x] **Software quality & governance:** versioned Spring v2 quality profile, blocking JUnit/ArchUnit/JaCoCo/SonarQube gates before image publication and GitOps, commit-linked findings, read-only MCP status, Backstage service card and shared agent skill. SonarQube is installed and started by `make up` and `make aws-up`.
- [x] **Quality-gated Spring service demo:** product spec, Golden Path implementation flow, ephemeral delivery and black-box E2E checks: [`demo/guides/quality-gated-spring.md`](demo/guides/quality-gated-spring.md).
- [x] **Zero-UI API-to-MCP Golden Path:** portal template and platform MCP tool, read-only allowlisted adapter skeleton and contract tests; two retail specs and repeatable synthetic SQL/CSV fixture. Demo app is generated by executing the specs.
- [x] **Supply chain:** SBOM (CycloneDX) and vulnerability scan (Trivy) in the pipeline, with a deterministic gate and commit-linked evidence; per-service status and "who uses this library" in the platform API, MCP, CLI and portal
- [x] **Platform agents:** version upgrade, API documentation, vulnerability remediation and pull request review (with an OWASP Top 10 security mode) agents run by the platform (one Job per task, own Git accounts, no cluster access), requested from the portal, `platformctl` or MCP; sample repositories in the Git server. Test and DevOps agents, AI gateway and knowledge base shown as coming soon
- [x] **Relation graph and message broker:** the catalog as a graph in FalkorDB (impact, needs, diagnosis with live state and search) from the CLI, MCP, the assistant and the portal; Kafka as a platform capability; a demo shop with a web, a BFF, five services and Kafka to break pieces live ([`demo/guides/what-breaks-if.md`](demo/guides/what-breaks-if.md))
- [ ] **GitOps:** Argo CD for the platform itself
- [ ] **Assess:** pulse check, DevEx survey and baseline scripts
- [ ] **AWS:** the platform on EKS with OpenTofu (done); next, login with Keycloak, and RDS and EKS compositions
- [ ] **Optimize:** agent identities (done: Keycloak, OAuth for MCP clients, team scope; people in the portal pending), AI gateway, agent-ready and LLM-powered service Golden Paths, AI metrics dashboard
- [ ] **Run:** tests for compositions and policies, automated upgrades, SLOs, runbooks and playbook
- [ ] Other clouds as overlays

---

## Previous version

The first version of the kit is still available at [jaruizes/platform-eng-starter-kit](https://github.com/jaruizes/platform-eng-starter-kit). It is a good reference for the GitOps control plane pattern with Argo CD and Crossplane v1 on AWS.
