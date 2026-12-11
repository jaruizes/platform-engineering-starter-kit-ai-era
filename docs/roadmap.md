# Roadmap and open points

What is done, what is next, and the known gaps between the target design and the code. What works today is described in [current state](current-state.md).

## Status by area

| Area | Status | Notes |
|---|---|---|
| Platform API, portal, CLI and platform MCP server | ✅ Done | One API, three channels, zero-UI mode |
| Identity for people and agents (Keycloak, OAuth for MCP clients, team scope, four eyes) | ✅ Done | See [identity and access](identity-and-access.md) |
| Spring service, Angular and API-to-MCP Golden Paths | ✅ Done | |
| Ephemeral environments | ✅ Done | Namespaces only, no vcluster |
| Capabilities from a definition (PostgreSQL, Kafka) | ✅ Done | In-cluster on AWS too; no RDS or MSK composition yet |
| Delivery (Gitea Actions, Argo CD), quality gate, supply chain | ✅ Done | |
| Engineering standards and relation graph | ✅ Done | |
| Platform agents (upgrade, API docs, vulnerability fix, PR review) | ✅ Done | Test and DevOps agents are "coming soon" |
| Platform on AWS (OpenTofu) | ✅ Done | Single presenter, local OpenTofu state |
| Demo as a series of episodes, with versions per audience and a recording guide | ✅ Done | Not yet rehearsed end to end on AWS |
| Real login on AWS (public domain, Keycloak in production mode) | 🚧 Partial | Keycloak runs in development mode with the kit's own CA |
| Cost per team | 🚧 Partial | Estimated per environment size in the composition, not measured |
| AI gateway (LiteLLM: models, quotas, cost per team and per agent) | 🗺️ Planned | "Coming soon" card in the portal |
| Knowledge base (RAG over documents) | 🗺️ Planned | "Coming soon" card in the portal |
| Observability (OpenTelemetry, Prometheus, Grafana) and FinOps (OpenCost) | 🗺️ Planned | Only the console's Prometheus endpoint exists |
| New service Golden Paths in Node.js and Python | 🗺️ Planned | |
| Agent-ready repository and LLM-powered service Golden Paths | 🗺️ Planned | |
| S3 bucket, search index, secrets vault | 🗺️ Planned | "Coming soon" cards |
| RDS and EKS compositions (managed AWS services for capabilities) | 🗺️ Planned | |
| Argo CD for the platform itself (GitOps of the platform) | 🗺️ Planned | Today `bootstrap/install.sh` applies it |
| Assess module (pulse check, DevEx survey, delivery baseline scripts) | 🗺️ Planned | |
| Run module (SLOs, runbooks, automated upgrades, playbook) | 🗺️ Planned | Policy and capability tests exist |
| Other clouds as overlays | 🗺️ Planned | |

## Next steps, in order of impact

1. **Rehearse the demo episodes on AWS** ([`demo/`](../demo/README.md)) and record them. The ones marked ⚠️ have not been run end to end on a cluster yet: the demo shop (episode 11), Codex and Gemini CLI against AWS (episode 4) and building a new capability live (episode 8).
2. **AI gateway and real cost.** LiteLLM with quotas per team, and cost per team and per agent task from measured data. It closes the third act of the demo ("what was created, by whom, and how much it costs").
3. **Resource profiles.** Measure what the platform consumes and offer profiles (for example minimal, demo, full) on top of the existing `PORTAL=false` and `DELIVERY=false` switches, to size the node group.
4. **Hardening list** (below), visible for anyone using the kit as an accelerator.

## Hardening before using it beyond a demo

- **Agent identity in Kubernetes.** Every agent reaches Kubernetes as the same service account (`platform-mcp`, by impersonation). Kyverno tells agents from people, but not one agent from another, so per-agent guardrails can only live in the platform API.
- **Hard-coded service account names.** Several policies repeat platform service account names as literals and others use variables. Centralize them so a fork cannot leave one behind.
- **Portal MCP token.** Agents read the portal MCP server with a shared bearer token, not with the person's identity.
- **Argo CD AppProject.** The `services` project lets service repositories deliver raw Deployments and Services into `env-*` namespaces (needed by the API-to-MCP Golden Path). Move that to a Crossplane composite with owner validation.
- **Keycloak in development mode** and a CA of the kit instead of a public certificate.
- **Single presenter.** OpenTofu state, CA and tokens live on one workstation.

## Known inconsistencies in the repository

- The client adapters (`.mcp.json`, Codex and Gemini settings) and several component READMEs still use `localhost` URLs as placeholders; on AWS the real ones come from `make info`.
- The capability acceptance tests ([`platform/capabilities/tools/e2e.py`](../platform/capabilities/tools/e2e.py)) default to `localhost` URLs: on AWS set `PLATFORM_MCP_URL` and `PLATFORM_ISSUER`. CI no longer runs them, since there is no local cluster.
- The capability definition schema keeps an `implementation.local` field for the in-cluster implementation.
