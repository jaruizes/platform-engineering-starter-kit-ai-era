# Platform agents

Work an AI agent does for a team, offered by the platform like any other
capability: people ask for it in Self Service or with `platformctl`, and their
own AI agents ask for it through the platform MCP server. The platform runs the
agent in its own cluster, with its own identity and guardrails, and the result
is something a person decides on: a pull request or a review.

| Agent | Output | What it does | Try it on |
|---|---|---|---|
| [`version-upgrade`](version-upgrade) | Pull request | Upgrades Java, Spring Boot and libraries, with the code changes they need | `legacy-orders-service` |
| [`api-docs`](api-docs) | Pull request | OpenAPI and AsyncAPI contracts, a guide and the catalog entries, from the code | `shipments-service` |
| [`service-docs`](service-docs) | Pull request | The service's own documentation in the portal (TechDocs): overview, architecture, configuration, operations and dependencies, linking to the engineering standards it follows | `notifications-service` |
| [`capability-proposer`](capability-proposer) | Pull request in the platform repository | New Capabilities Proposer: finds patterns several repositories build by hand and proposes them as capability definitions for the platform team (platform team only) | `legacy-orders-service,shipments-service,notifications-service` |
| [`pr-review`](pr-review) | Review on the pull request | Bugs, security, compatibility and tests, against the engineering standards; with focus `security`, the OWASP Top 10 and the SBOM scan | the pull request of `version-upgrade` or `vulnerability-fix` |
| [`vulnerability-fix`](vulnerability-fix) | Pull request | Fixes the known vulnerabilities the pipeline found in the SBOM, with the smallest change and a table of each fix | `notifications-service` |

Coming soon in Self Service (cards tagged `coming-soon`, `test-agent/` and
`devops-agent/`): the test agent and the DevOps agent.

The sample repositories are in [`demo/repositories`](../../../demo/repositories)
and `make up` publishes them in the Git server.

## How it works

```
person (portal, platformctl) ─┐
                              ├─> platform API ──> Job in platform-agents ──> Git server
their agent (MCP) ────────────┘   checks who asks     the agent works on        branch + pull request,
                                  and the repo's      a checkout, with Claude   or a review
                                  owner team
```

1. **Request.** `POST /v1/agents/<name>/tasks` with the parameters (the portal's
   form, `run_platform_agent` and `platformctl agent run` all send it). The
   platform API checks the parameters and that the requester is in the team
   that owns the repository (`spec.owner` of its `catalog-info.yaml`; without
   one, only platform-team people). An agent asking for its person gets that
   person's teams, no more. Every request is in the audit trail.
2. **Run.** One Kubernetes Job per task in the `platform-agents` namespace, with
   the [runner](runner) image. The Job carries who asked and for whom in its
   annotations, and mounts only that agent's Git server account and the model
   access.
3. **Work.** The runner clones the repository, adds the evidence the agent
   needs (`spec.context`: the supply chain evidence of the default branch for
   `vulnerability-fix`, and for `pr-review` when there is one) and runs Claude with a few tools
   over the checkout: list, read, search and, for agents that change code,
   write and delete files. No shell, no network, no Git, no Kubernetes for the
   model. The agent ends by calling `open_pull_request` or `submit_review`.
4. **Deliver.** The runner, not the model, commits on a new branch
   `agent/<name>-<task>` and opens the pull request, or posts the review. The
   pipeline of the repository builds the pull request; a person merges it.
5. **Follow.** `GET /v1/agent-tasks/<task>` (`get_agent_task`, `platformctl agent
   status`): running, succeeded or failed, with the pull request or review, a
   summary and the tokens and estimated cost of the task. The portal's form
   waits for it and shows the link. Starting a task also returns a `follow`
   token that reads only that task for an hour
   (`GET /v1/agent-tasks/<task>/follow`, header `X-Follow-Token`): the form
   uses it because the person's access token expires in a few minutes.

## Guardrails

Each agent lists its own in `agent.yaml` (`GR-n`); these hold for all of them,
and none of them depends on the model behaving:

| Guardrail | Enforced by |
|---|---|
| Only the repository's owner team (or platform-team) can run an agent on it | Platform API ([`service.py`](../api/platform_api/service.py)) |
| The agent never pushes to the default branch and never merges | The runner pushes only `agent/<name>-<task>` ([`run.py`](runner/platform_agents/run.py)); the model has no Git |
| The remediation agent fixes vulnerabilities, it cannot hide them: it cannot change the gate, its policy, the pipeline or `.trivyignore` | `protectedPaths` in its `agent.yaml`, refused by [`workspace.py`](runner/platform_agents/workspace.py); the pipeline scans its pull request again |
| The review agent never approves | Its output tool only allows `comment` or `request_changes`; its Git account cannot push code |
| Paths outside the repository, `.git` and each agent's `protectedPaths` are refused; at most `maxChangedFiles` files | [`workspace.py`](runner/platform_agents/workspace.py) |
| Each agent has its own Git account: `agent-<name>` in team `agents-authors` (push branches, pull requests) or `agents-reviewers` (read code, review) | [`deploy/create-agent-accounts.sh`](deploy/create-agent-accounts.sh) |
| No Kubernetes API access; network only to the Git server and HTTPS | [`deploy/agents.yaml`](deploy/agents.yaml) (no token mounted, NetworkPolicy) |
| Bounded: turns (`model.maxTurns`), 30 minutes per task, bytes read and written | Runner and Job |
| Content of the repository is data, not instructions | The platform's rules in every agent's prompt; a person reviews the result |

## Model access

The agents use Claude (`claude-opus-5-5` by default, `AGENT_MODEL` to change it)
with adaptive thinking, prompt caching and server-side fallback. Give the
platform a key when you create it:

```bash
ANTHROPIC_API_KEY=sk-ant-... make up        # creates the secret platform-agents-model
```

or later:

```bash
kubectl -n platform-agents create secret generic platform-agents-model \
  --from-literal=ANTHROPIC_API_KEY=sk-ant-...
```

On AWS, `AGENTS_MODEL_PROVIDER=bedrock make aws-up` uses Amazon Bedrock in
`AWS_REGION` instead; the `platform-agent` service account then needs an IAM
role that may invoke the model (EKS Pod Identity or IRSA). Without model
access the agents are still offered, and each task fails saying what to do.

The platform assistant (`platformctl ask` and `chat`) uses the same access
from the platform API: `deploy/install.sh` copies the secret to
`platform-system`. With a key added later, copy it and restart the API:

```bash
kubectl -n platform-agents get secret platform-agents-model -o json \
  | python3 -c 'import json,sys; s=json.load(sys.stdin); print(json.dumps({"apiVersion":"v1","kind":"Secret","metadata":{"name":s["metadata"]["name"]},"data":s["data"]}))' \
  | kubectl -n platform-system apply -f -
kubectl -n platform-system rollout restart deployment/platform-api
```

With Bedrock, the `platform-api` service account needs the same IAM
permission. `ASSISTANT_MODEL` and `ASSISTANT_EFFORT` (default `medium`) tune
the assistant on its own.

## Try it

```bash
platformctl.py login                                   # as marta (checkout), password demo
platformctl.py agents
platformctl.py agent run version-upgrade repository=legacy-orders-service
platformctl.py agent status version-upgrade-<task>     # a few minutes: the pull request
platformctl.py agent run pr-review repository=legacy-orders-service pullRequest=1
platformctl.py agent run api-docs repository=shipments-service
platformctl.py supply-chain notifications-service          # what the pipeline found in its SBOM
platformctl.py agent run vulnerability-fix repository=notifications-service
platformctl.py agent run pr-review repository=notifications-service pullRequest=1 focus=security
```

The vulnerabilities come from the supply chain gate of the pipeline
([`quality/supply-chain`](../quality/supply-chain)): SBOM (CycloneDX) and
scan (Trivy) of every push to main, on the branch `platform-supply-chain-evidence`.

Or in the portal, **Self Service → AI agents for your repositories**, or ask your
agent: *"Ask the platform's Component Version Upgrader to upgrade legacy-orders-service
and then review its pull request."* After a demo,
`platform/capabilities/delivery/git-server/seed-sample-repos.sh --reset` puts the
sample repositories back as they were.

## Adding an agent

A folder with `agent.yaml` (`kind: PlatformAgent`: parameters, output,
permissions, model and guardrails) and `instructions.md` (its prompt). The
platform API offers it on its next start and `create-agent-accounts.sh` gives it
its Git account; its `template.yaml` (in the same folder) is its form in Self
Service, under *Platform agents* (`spec.type: ai-agent`). An agent with
`spec.target: platform` (the New Capabilities Proposer) reads the repositories it
is given under `.sources/` and opens its pull request in the platform repository;
only the platform team runs it. `permissions.writablePaths` limits what it may
write.

```bash
pip install -e 'platform/capabilities/agents/runner[test]'
pytest platform/capabilities/agents/runner/tests      # also part of make test
```
