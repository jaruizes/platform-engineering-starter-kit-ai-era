#!/usr/bin/env bash
# Gives every platform agent its own account in the Git server, so what each
# agent does is recorded under its own name and it gets only what it needs:
#   - agents that change code (permissions.write: true) push branches and open
#     pull requests (team "agents-authors");
#   - the others read code and review pull requests (team "agents-reviewers").
# Each account's password is in the secret agent-<name>-git of platform-agents,
# which only that agent's tasks mount.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
GIT_URL="${GIT_URL:-http://localhost:3000}"
secret() { kubectl -n platform-system get secret "$1" -o jsonpath="{.data.$2}" | base64 -d; }
admin="$(secret gitea-admin username)"
admin_password="$(secret gitea-admin password)"
api() { curl -fsS -u "$admin:$admin_password" -H 'Content-Type: application/json' "$@"; }
random() { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c "$1"; }

for _ in $(seq 1 30); do api "$GIT_URL/api/v1/version" >/dev/null 2>&1 && break; sleep 2; done

team_id() {
  local name="$1" description="$2" units="$3"
  local id
  id="$(api "$GIT_URL/api/v1/orgs/platform/teams/search?q=$name" \
    | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]; print(d[0]["id"] if d else "")')"
  if [[ -z "$id" ]]; then
    id="$(api -X POST "$GIT_URL/api/v1/orgs/platform/teams" -d "{
        \"name\": \"$name\", \"description\": \"$description\", \"permission\": \"write\",
        \"includes_all_repositories\": true, \"units_map\": $units}" \
      | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')"
  fi
  echo "$id"
}

authors="$(team_id agents-authors "Platform agents that open pull requests" \
  '{"repo.code": "write", "repo.pulls": "write", "repo.issues": "read", "repo.actions": "read"}')"
reviewers="$(team_id agents-reviewers "Platform agents that review pull requests" \
  '{"repo.code": "read", "repo.pulls": "write", "repo.issues": "read", "repo.actions": "read"}')"

for definition in "$ROOT"/platform/capabilities/agents/*/agent.yaml; do
  name="$(basename "$(dirname "$definition")")"
  user="agent-$name"
  if ! kubectl -n platform-agents get secret "agent-$name-git" >/dev/null 2>&1; then
    kubectl -n platform-agents create secret generic "agent-$name-git" \
      --from-literal=username="$user" --from-literal=password="$(random 24)" >/dev/null
  fi
  password="$(kubectl -n platform-agents get secret "agent-$name-git" -o jsonpath='{.data.password}' | base64 -d)"
  body="$(python3 -c '
import json,sys
print(json.dumps({"username": sys.argv[1], "password": sys.argv[2], "email": sys.argv[1] + "@agents.starterkit.local",
                  "full_name": sys.argv[3], "must_change_password": False}))' "$user" "$password" "Platform agent: $name")"
  if api "$GIT_URL/api/v1/users/$user" >/dev/null 2>&1; then
    # Keep the account's password in step with its secret.
    api -X PATCH "$GIT_URL/api/v1/admin/users/$user" \
      -d "$(python3 -c 'import json,sys; print(json.dumps({"login_name": sys.argv[1], "source_id": 0, "password": sys.argv[2], "must_change_password": False}))' "$user" "$password")" >/dev/null
  else
    api -X POST "$GIT_URL/api/v1/admin/users" -d "$body" >/dev/null
  fi
  if grep -A4 '^  permissions:' "$definition" | grep -q 'write: true'; then team="$authors"; else team="$reviewers"; fi
  api -X PUT "$GIT_URL/api/v1/teams/$team/members/$user" >/dev/null
  echo "Git server account '$user' for the $name agent."
done
