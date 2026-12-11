# platformctl

The platform from the terminal, without a portal: a thin channel of the
[platform API](../../capabilities/api), like the portal and the platform MCP
server. Only the Python standard library (and PyYAML to read YAML definitions).

You sign in once with the platform's identity provider (Keycloak, device
flow: it prints a link to open in a browser). The platform API knows who you
are and which teams you are in; you never state it.

```bash
platform/access/cli/platformctl.py login        # marta / demo on make up
platform/access/cli/platformctl.py whoami
platform/access/cli/platformctl.py overview     # how the platform is now, for your teams
platform/access/cli/platformctl.py request-environment checkout pr-123 "Test PR 123"
platform/access/cli/platformctl.py environments
platform/access/cli/platformctl.py create spring-service name=loyalty-points \
  description="Loyalty points" owner=checkout module=points environment=pr-123
platform/access/cli/platformctl.py delete-environment pr-123
platform/access/cli/platformctl.py propose my-capability.yaml   # platform-team only
platform/access/cli/platformctl.py approvals                     # agents' requests of your teams
platform/access/cli/platformctl.py approve <id> --note "Load test"   # approvers, never for yourself
platform/access/cli/platformctl.py reject <id> --note "Use a medium one"
platform/access/cli/platformctl.py ask "what breaks if legacy-orders-service fails?"
platform/access/cli/platformctl.py chat                          # a conversation (/new, /exit)
```

`ask` and `chat` talk to the platform assistant (`POST /v1/assistant`, in
[`assistant.py`](../../capabilities/api/platform_api/assistant.py)): Claude
runs in the platform, with the platform's model access, and its tools are the
platform's own operations with your identity, plus the catalog and the
engineering standards. It reads on its own; every change it proposes is shown
and runs only after your `y` (`--yes` accepts them all, `--json` never does).
It answers in your language and never decides on approvals.

On a terminal the output is in color: a status dot per row (green ready,
yellow working or waiting for a person, red failed or denied), team chips and
a `↳` line with the next step. `NO_COLOR=1` turns colors off and
`PLATFORM_COLOR=always` forces them; `--json` (before the command) prints the
platform's answer as it is, for scripts and agents. `agent run ... --wait`
waits for the pull request or the review. Tests: `pytest platform/access/cli/tests`
(part of `make test`).

The people you can sign in as are in [users and teams](../../../demo/users-and-teams.md) (`make info` prints them with their password). Every command with demo examples: [demo/platformctl.md](../../../demo/platformctl.md).

Tokens are kept in `~/.config/platformctl/` (readable only by you) and
refreshed while the session lasts.

**Codex** has no OAuth sign-in of its own for MCP servers: get it a token of
the `codex` client, for you, and Codex sends it as `PLATFORM_TOKEN`
([`.codex/config.toml`](../../ai/agent-tooling/clients/codex/config.toml)):

```bash
platform/access/cli/platformctl.py login --client codex
export PLATFORM_TOKEN="$(platform/access/cli/platformctl.py token --client codex)"
```

| Setting | Default |
|---|---|
| `PLATFORM_API_URL` | `https://<host>:8083` (`make info` prints it; the code default is `http://localhost:8083`), with the demo CA trusted (`SSL_CERT_FILE`) |
| `PLATFORM_ISSUER` | `http://localhost:8180/realms/platform`; on AWS `https://<host>:8180/realms/platform` |
| `PLATFORM_TOKEN` | An access token to use instead of the one from `login` (automation) |
