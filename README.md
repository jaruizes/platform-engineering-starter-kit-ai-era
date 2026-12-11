# Platform Engineering Starter Kit: AI Era

A Thinnest Viable Platform that serves **developers and AI agents with the same capabilities**: governed self-service on Golden Paths, inside guardrails, through a portal, a CLI and an MCP server.

It is both a **demo** ([a series of short episodes](demo/README.md), from a person using the portal to an agent building a platform capability) and an **accelerator** (fork it and adapt it). It is the second generation of the [Platform Engineering Starter Kit](https://github.com/jaruizes/platform-eng-starter-kit).

> **Status: work in progress.** See [what works today](docs/current-state.md) and the [roadmap](docs/roadmap.md).

## What it is

```mermaid
flowchart LR
  person["People"] --> portal["Portal<br/>Backstage"] & cli["CLI<br/>platformctl"]
  agent["AI agents"] --> mcp["Platform MCP server"]
  portal & cli & mcp --> api["Platform API<br/>identity · Golden Paths · approvals"]
  api --> k8s["Kubernetes on EKS<br/>Crossplane v2 · Kyverno · Argo CD"]
```

- **One platform API, three channels.** The portal, `platformctl` and the MCP server are thin adapters. Everything works without the portal too.
- **Identity for people and agents** with Keycloak. Every request is authorized by the API and checked again by Kyverno, and agents never approve.
- **Golden Paths:** Spring services, Angular apps, API-to-MCP adapters, ephemeral environments, PostgreSQL and Kafka, with delivery, quality gates and supply chain built in.
- **Capabilities defined by people and built by agents**, proven by a traceability matrix.
- **Context for agents:** versioned engineering standards, a relation graph ("what breaks if X fails") and shared skills for Claude Code, Codex and Gemini CLI.

## What it contains

| Folder | Content |
|---|---|
| [`platform/access`](platform/access) | Portal (Backstage), platform MCP server, `platformctl` CLI and identity (Keycloak) |
| [`platform/capabilities`](platform/capabilities) | Platform API, Golden Paths, infrastructure capabilities, delivery, quality and platform agents |
| [`platform/cognitive`](platform/cognitive) | Engineering standards and the relation graph |
| [`platform/ai/agent-tooling`](platform/ai/agent-tooling) | Skills, `AGENTS.md` and client adapters for coding agents |
| [`platform/governance/policies`](platform/governance/policies) | Guardrails as code (Kyverno) |
| [`platform/integrations/crossplane`](platform/integrations/crossplane) | Crossplane control plane support |
| [`bootstrap`](bootstrap) | AWS infrastructure (OpenTofu) and the platform installer |
| [`demo`](demo) | Demo episodes (one script each, ready to record), specs, data, sample repositories and users |
| [`docs`](docs) | Architecture, current state and roadmap |

## Run it

The platform runs on AWS (Amazon EKS). You need an AWS account, plus [OpenTofu](https://opentofu.org) 1.8+, the AWS CLI v2, `kubectl`, `helm`, Docker with `buildx`, `openssl` and `curl` on your computer.

```bash
export AWS_ACCESS_KEY_ID=... AWS_SECRET_ACCESS_KEY=... AWS_REGION=eu-west-1
export ANTHROPIC_API_KEY=...   # optional: model access for the platform agents and the assistant

make up      # VPC, EKS, ECR and HTTPS load balancer, then the platform (about 30 minutes)
make info    # URLs, users and passwords, and how to connect Claude Code and platformctl
make down    # delete everything
```

Only your public IP can reach it (`ALLOWED_CIDRS` adds more). It costs about 0.55 USD per hour while it is up. Details, options and security: [`bootstrap/aws/README.md`](bootstrap/aws/README.md).

Other commands: `make help`. Checks without a cluster: `make check`, `make test` and `make policies`.

## Documentation

- [What works today and highlights](docs/current-state.md)
- [Logical architecture](docs/logical-architecture.md)
- [Physical architecture](docs/physical-architecture.md)
- [Roadmap and open points](docs/roadmap.md)
- [Identity and access](docs/identity-and-access.md)
- [Platform capabilities](platform/capabilities/README.md)
- [Connecting coding agents](platform/ai/agent-tooling/README.md)
- [Demo](demo/README.md)
