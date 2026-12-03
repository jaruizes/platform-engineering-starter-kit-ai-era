---
name: platform-golden-paths
description: Use when the user needs an environment, wants to deploy or test a service, or asks about environments, costs or approvals on the internal platform. Gets them through the platform Golden Paths instead of writing infrastructure code.
---

# Using the platform Golden Paths

This company has an Internal Developer Platform. Do not write Terraform,
Kubernetes manifests or cloud CLI commands to get infrastructure. Use the
platform, through its two MCP servers:

- `portal` (the developer portal, read-only) gives context: the catalog, who
  owns what, which environments a team has, live status and pending approvals.
- `platform` (the platform MCP server) acts: it requests environments and
  deploys services through the Golden Paths. You sign in to it for the user
  (OAuth, the first time): you act on their behalf, with their teams and
  nothing more, and the agent guardrails apply on top.

To create the code of a new service (a new repository), follow the
`spring-service` skill: it uses `create_service`, not a hand-made scaffold.

Besides environments and services, the platform offers capabilities such as
a PostgreSQL database. `list_golden_paths` lists them with their parameters
and guardrails; request one with `request_capability` and follow it with
`get_capability_request`. Each capability has its own skill (for example
`postgres-database`) with the details.

## Steps

1. Find the team. If the user did not say, look for the service in the catalog
   (`catalog.query-catalog-entities` or `catalog.get-catalog-entity`) and use
   its owner. `whoami` shows the user's teams: you can only request, deploy,
   read and delete for those. If the team is not one of them, tell the user;
   do not try another team. A `denied` answer for team scope is final.
2. Check the team before asking for anything: `platform.get-team-usage` tells
   you its environments, its daily cost and how many environment slots are
   free (at most 3 per team). If there are none free, tell the user which
   environments exist instead of trying.
3. Request what is needed with `request_environment` (small by default, a time
   to live that fits the task, at most 72 hours) and then `deploy_service`.
4. If the answer is `pending_approval`, a guardrail sent it to a human. Tell
   the user, give them the approval id, and say that an approver of the team,
   other than them, decides in the portal's AI Platform page or with
   `platformctl approve <id>` (nobody approves what their own agent asked
   for). Offer a small environment if that is enough. Never try to approve
   it yourself.
5. If the answer is `denied`, explain the guardrail in one sentence and
   propose a request that fits it.
6. When the work is done, offer to delete the environment with
   `delete_environment` to free the team's budget.

## The platform's own agents

The platform also runs agents of its own on the repositories of the user's
teams (`list_platform_agents`): `version-upgrade`, `api-docs`,
`service-docs` (the repository's documentation in the portal) and
`vulnerability-fix` open a pull request; `capability-proposer` (platform team
only) looks for patterns in the repositories it is given and proposes new
capabilities in a pull request of the platform repository, `pr-review` reviews one (with
`focus: security`, against the OWASP Top 10). Use them when the user asks for that work
instead of doing it yourself in their checkout: `run_platform_agent`, then
`get_agent_task` every minute or two until it succeeds or fails, and give the
user the link and the summary. Never merge or approve what they produce: a
person of the team decides.

## Guardrails you will meet

- Agents can only get small environments on their own.
- Environments live at most 72 hours, and each team has at most 3.
- Agents only deploy into ephemeral environments (`env-*` namespaces).
- Every request records that it came from an agent, and which one.
