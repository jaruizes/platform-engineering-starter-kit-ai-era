# Logical architecture

How the platform is organized by responsibility, and how a request flows through it. Where each piece runs is in the [physical architecture](physical-architecture.md).

## Layers

```mermaid
flowchart TB
  subgraph consumers["Consumers"]
    dev["Developers and product teams"]
    ops["Platform team and SRE"]
    agents["AI agents<br/>(coding agents and platform agents)"]
  end

  subgraph access["Access and experience · platform/access"]
    portal["Developer portal<br/>Backstage"]
    cli["platformctl CLI"]
    mcp["Platform MCP server<br/>actions"]
    pmcp["Portal MCP actions<br/>context, read-only"]
    idp["Identity<br/>Keycloak"]
  end

  subgraph core["Core engineering · platform/capabilities"]
    api["Platform API<br/>authorization, Golden Paths, approvals"]
    gp["Golden Paths<br/>Spring · Angular · API-to-MCP"]
    infra["Infrastructure self-service<br/>environments · PostgreSQL · Kafka"]
    delivery["Delivery<br/>Gitea · Gitea Actions · Argo CD"]
    quality["Quality and supply chain<br/>SonarQube · ArchUnit · SBOM · Trivy"]
    pagents["Platform agents<br/>one Job per task"]
  end

  subgraph cognitive["Cognitive and knowledge · platform/cognitive"]
    standards["Engineering standards<br/>per architecture and version"]
    rgraph["Relation graph<br/>FalkorDB"]
  end

  subgraph ai["AI and agent tooling · platform/ai"]
    skills["Skills and AGENTS.md<br/>Claude Code · Codex · Gemini CLI"]
  end

  subgraph governance["Governance · platform/governance"]
    kyverno["Guardrails as code<br/>Kyverno"]
  end

  subgraph integrations["Technology integrations · platform/integrations"]
    xp["Crossplane v2<br/>composite resources"]
  end

  dev --> portal & cli
  ops --> portal & cli
  agents --> mcp & pmcp
  agents -.reads.-> skills
  portal & cli & mcp --> api
  portal & cli & mcp & api -.tokens.-> idp
  pmcp --> standards
  api --> gp & infra & delivery & quality & pagents & rgraph
  infra --> xp
  xp --> kyverno
```

| Layer | Folder | Responsibility |
|---|---|---|
| Access and experience | [`platform/access`](../platform/access) | Channels (portal, CLI, MCP servers) with no capability logic, and identity (Keycloak) for people, teams and agents |
| Core engineering | [`platform/capabilities`](../platform/capabilities) | The platform API, Golden Paths, infrastructure capabilities, delivery, quality, supply chain and platform agents |
| Cognitive and knowledge | [`platform/cognitive`](../platform/cognitive) | Versioned engineering standards and the relation graph, served only through the platform API and the portal |
| AI and agent tooling | [`platform/ai/agent-tooling`](../platform/ai/agent-tooling) | Shared skills, instructions and client adapters for coding agents |
| Governance | [`platform/governance/policies`](../platform/governance/policies) | Organization-wide Kyverno policies: identity stamping, cost, agent guardrails, team membership, audit trail |
| Technology integrations | [`platform/integrations/crossplane`](../platform/integrations/crossplane) | Crossplane composition functions and RBAC |
| Bootstrap | [`bootstrap`](../bootstrap) | AWS infrastructure (OpenTofu) and the platform installer |

## Principles

- **Capabilities do not depend on a channel.** Everything lives in the platform API; the portal, the CLI and the MCP server are thin adapters. A capability works with the portal, without it (`PORTAL=false`) or with another portal.
- **Two lines of control.** The platform API authorizes with the caller's identity. Kyverno checks again in Kubernetes admission, so a bug in one channel cannot skip a guardrail.
- **An agent never has more permissions than the person it works for.** Agent guardrails apply on top of the person's team scope, and agents can never approve.
- **One source of truth per concern.** Standards, skills and capability definitions exist once; channels and clients link to them.

## Identity

```mermaid
flowchart LR
  subgraph who["Who acts"]
    p["Person<br/>(portal, platformctl)"]
    a["Agent for a person<br/>(Claude Code, Gemini CLI: OAuth)"]
    aa["Autonomous agent<br/>(ci-agent: client credentials)"]
  end
  kc["Keycloak realm platform<br/>teams as groups, approver role"]
  api["Platform API"]
  k8s["Kubernetes API"]
  p & a & aa -->|sign in| kc
  kc -->|token: person, agent, teams| api
  api -->|"people: platform-api service account<br/>agents: impersonates platform-mcp"| k8s
  k8s --> ky["Kyverno stamps requester<br/>and applies agent guardrails"]
```

Every request is stamped with who acts, on whose behalf and for which team, from the Keycloak token. The full design (use cases, token claims, delegation, open questions) is in [identity and access](identity-and-access.md).

## Flow: an agent asks for an environment

```mermaid
sequenceDiagram
  autonumber
  actor Agent as Coding agent (for Marta)
  participant MCP as Platform MCP server
  participant API as Platform API
  participant K8s as Kubernetes + Kyverno
  participant XP as Crossplane
  actor Approver as Approver of the team

  Agent->>MCP: request_environment(team, size=small)
  MCP->>API: same request + Marta's token
  API->>API: Marta is in the team? budget left?
  API->>K8s: create Environment (as an agent)
  K8s->>K8s: stamp requester, agent guardrails, cost
  K8s->>XP: Environment accepted
  XP-->>Agent: namespace env-*, quota, RBAC, TTL

  Agent->>MCP: request_environment(size=large)
  MCP->>API: same request
  API-->>Agent: pending human approval (approval id)
  Approver->>API: approve (portal or platformctl, four eyes)
  API->>K8s: create Environment, approved-by stamped
```

## Flow: a code Golden Path

```mermaid
flowchart LR
  req["create_service / create_angular_app<br/>(portal, CLI or MCP)"] --> api["Platform API<br/>renders the skeleton"]
  api --> repo["Repository in Gitea<br/>standards, AGENTS.md, pipeline"]
  repo --> ci["Gitea Actions<br/>tests · ArchUnit · JaCoCo · SonarQube<br/>SBOM · Trivy"]
  ci -->|gates pass| img["Image in ECR"]
  ci -->|"commit-linked evidence<br/>(in the repository, read by the API)"| repo
  img --> argo["Argo CD ApplicationSet"]
  repo --> argo
  argo --> env["SpringService / App<br/>in an env-* namespace"]
  env --> rgraph["Catalog and relation graph"]
```

## Flow: a new platform capability

```mermaid
flowchart LR
  def["1 · Define<br/>a person writes capability.yaml<br/>(portal form → pull request)"] --> build["2 · Build<br/>an agent generates XRD, composition,<br/>policies, tests, docs and skill"]
  build --> check["3 · Check<br/>make capability NAME=…<br/>writes TRACEABILITY.md"]
  check --> val["4 · Validate<br/>a person reviews the matrix and merges"]
  val --> avail["Available in portal, CLI and MCP<br/>with its guardrails"]
```

Details: [`platform/capabilities/README.md`](../platform/capabilities/README.md).

## Ownership rules

- User-facing adapters go in `platform/access`; they never implement a capability.
- A capability keeps its contract, composition, policies, examples, tests and docs together under `platform/capabilities/<category>/<name>`. Shared lifecycle tooling stays in `platform/capabilities/tools`.
- Standards are a single knowledge source. Skills reference them, never copy them.
- Organization-wide policies live in governance; capability-specific policies live with their capability.
- Client discovery files at the repository root (`.claude`, `.codex`, `.gemini`, `.agents`, `.mcp.json`) are symlinks into `platform/ai/agent-tooling`.
