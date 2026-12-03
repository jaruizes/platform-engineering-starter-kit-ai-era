#!/usr/bin/env bash
# What you need to use the platform, read from the cluster: where to open
# each part, who to sign in as and with which password, how to connect an
# agent and the terminal, and the administrator accounts. make up and
# make aws-up print it at the end; make info prints it again at any time.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NS=platform-system

if [[ -t 1 ]]; then
  bold=$'\033[1m' blue=$'\033[1;34m' green=$'\033[32m' yellow=$'\033[33m' dim=$'\033[2m' off=$'\033[0m'
else
  bold="" blue="" green="" yellow="" dim="" off=""
fi
section() { printf '\n%s%s%s\n' "$blue" "$1" "$off"; }
row() { printf '  %-30s %s\n' "$1" "$2"; }
note() { printf '  %s%s%s\n' "$dim" "$*" "$off"; }
read_secret() {  # namespace secret key
  kubectl -n "$1" get secret "$2" -o jsonpath="{.data.$3}" 2>/dev/null | base64 -d 2>/dev/null
}

if ! kubectl get namespace "$NS" >/dev/null 2>&1; then
  echo "No platform in the current kubectl context ($(kubectl config current-context 2>/dev/null || echo none)). Run make up or make aws-up." >&2
  exit 1
fi

# Where the platform is published (install.sh records it).
base="$(kubectl -n "$NS" get configmap platform-access -o jsonpath='{.data.baseUrl}' 2>/dev/null)"
base="${base:-http://localhost}"
ca=""
aws_state="$ROOT/deploy/aws"/.state   # created by make aws-up
[[ "$base" == https://* && -f "$aws_state/ca.pem" ]] && ca="$aws_state/ca.pem"
where="local (k3d)"
[[ "$base" != http://localhost ]] && where="${base#*://}"

people_password="$(read_secret "$NS" identity-demo password)"
keycloak_admin="$(read_secret "$NS" keycloak-admin password)"
git_developer="$(read_secret "$NS" gitea-developer password)"
sonar_admin="$(read_secret "$NS" sonar-admin-auth password)"
portal_mcp_token="$(read_secret "$NS" portal-mcp-token token)"

line="$(printf '%.0s─' $(seq 1 78))"
printf '\n%s%s%s\n' "$bold" "$line" "$off"
printf '%s  Platform ready: %s%s\n' "$bold" "$where" "$off"
printf '%s%s%s\n' "$bold" "$line" "$off"

section "1. Sign in (portal, platformctl and agents)"
row "Password of every person:" "${green}${people_password:-?}${off}"
python3 - "$ROOT/platform/access/identity/organization.yaml" <<'PY' 2>/dev/null || note "People: demo/users-and-teams.md"
import sys, yaml
org = yaml.safe_load(open(sys.argv[1]))
for team in org["teams"]:
    members = [f"{p['name']}{' (approver)' if 'approver' in p.get('roles', []) else ''}"
               for p in org["people"] if team["name"] in p.get("teams", [])]
    print(f"  {team['name'] + ':':30} {', '.join(members)}")
PY
note "Who is who, and what each one may do: demo/users-and-teams.md"

section "2. Open"
row "Developer portal (Backstage)" "$base:7007"
row "Console (read-only)" "$base:8080"
row "Git server (Gitea)" "$base:3000"
row "Argo CD (GitOps, read-only)" "$base:8082"
row "Identity (Keycloak account)" "$base:8180/realms/platform/account"
row "SonarQube" "kubectl -n quality port-forward svc/sonarqube 9000:9000, then http://localhost:9000"
[[ -n "$ca" ]] && note "First time on this computer, trust the demo CA (macOS):" \
  && note "  sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain $ca"

section "3. Connect your agent (Claude Code)"
if [[ "$base" == http://localhost ]]; then
  note "This folder's .mcp.json already has both servers: open claude here. From another folder:"
else
  note "Local scope: it takes precedence over this folder's .mcp.json; make aws-down removes it."
fi
printf '    claude mcp add --scope local --transport http --client-id claude-code --callback-port 33418 \\\n'
printf '      platform %s:8081/mcp\n' "$base"
printf '    claude mcp add --scope local --transport http portal %s:7007/api/mcp-actions/v1/context \\\n' "$base"
printf '      --header "Authorization: Bearer %s"\n' "${portal_mcp_token:-<portal-mcp-token>}"
[[ -n "$ca" ]] && printf '    NODE_EXTRA_CA_CERTS=%s claude\n' "$ca"
note "The platform server opens the Keycloak sign-in on first use: sign in as a person of step 1."

section "4. Use the terminal (platformctl)"
if [[ "$base" != http://localhost ]]; then
  printf '    export PLATFORM_API_URL=%s:8083 PLATFORM_ISSUER=%s:8180/realms/platform%s\n' \
    "$base" "$base" "${ca:+ SSL_CERT_FILE=$ca}"
fi
printf '    platform/access/cli/platformctl.py login\n'
printf '    platform/access/cli/platformctl.py whoami\n'
note "Every command, with examples: demo/platformctl.md"
[[ -n "$ca" ]] && note "Clone from the Git server: git config --global http.$base:3000/.sslCAInfo $ca"

section "5. Administrator accounts"
row "Keycloak admin console" "$base:8180/admin  ·  admin / ${keycloak_admin:-?}"
row "Git server, push as" "developer / ${git_developer:-?}"
[[ -n "$sonar_admin" ]] && row "SonarQube" "admin / $sonar_admin"

section "6. Platform agents"
if kubectl -n platform-agents get secret platform-agents-model >/dev/null 2>&1; then
  row "Model access" "${green}configured${off} (secret platform-agents-model: agents and platformctl ask)"
else
  row "Model access" "${yellow}not configured${off}: the agents are offered, their tasks fail; no platformctl ask"
  note "Give it a key: ANTHROPIC_API_KEY=sk-ant-... make up  (or see platform/capabilities/agents/README.md)"
fi

section "Next"
row "The demo, step by step" "demo/README.md"
row "Before every demo" "make demo-reset"
row "This summary again" "make info"
[[ "$base" != http://localhost ]] && row "When you are done" "make aws-down" || row "When you are done" "make down"
echo
