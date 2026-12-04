#!/usr/bin/env bash
# Publishes the sample repositories (demo/repositories/<name>) in the
# platform organization of the Git server, for the platform agents to work
# on. Existing ones are left as they are; with --reset they start again.
# SAMPLES=<folder> publishes the repositories of another folder (the demo
# shop: SAMPLES=demo/shop, through make shop-up).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
GIT_URL="${GIT_URL:-http://localhost:3000}"
user="$(kubectl -n platform-system get secret gitea-admin -o jsonpath='{.data.username}' | base64 -d)"
password="$(kubectl -n platform-system get secret gitea-admin -o jsonpath='{.data.password}' | base64 -d)"
api() { curl -fsS -u "$user:$password" -H 'Content-Type: application/json' "$@"; }

for _ in $(seq 1 30); do api "$GIT_URL/api/v1/version" >/dev/null 2>&1 && break; sleep 2; done

SAMPLES="${SAMPLES:-demo/repositories}"
[[ "$SAMPLES" = /* ]] || SAMPLES="$ROOT/$SAMPLES"

for source in "$SAMPLES"/*/; do
  [[ -f "$source/catalog-info.yaml" ]] || continue
  name="$(basename "$source")"
  repo="platform/$name"
  if api "$GIT_URL/api/v1/repos/$repo" >/dev/null 2>&1; then
    if [[ "${1:-}" != "--reset" ]]; then
      echo "Sample repository already there: $GIT_URL/$repo"
      continue
    fi
    api -X DELETE "$GIT_URL/api/v1/repos/$repo" >/dev/null
  fi
  description="$(sed -n 's/^  description: //p' "$source/catalog-info.yaml" | head -1)"
  api -X POST "$GIT_URL/api/v1/orgs/platform/repos" \
    -d "$(python3 -c 'import json,sys; print(json.dumps({"name": sys.argv[1], "description": sys.argv[2], "default_branch": "main"}))' "$name" "$description")" >/dev/null
  work="$(mktemp -d)"
  cp -R "$source/." "$work"
  (
    cd "$work"
    git init -q -b main
    git -c user.name="Checkout team" -c user.email="checkout@starterkit.local" add -A
    git -c user.name="Checkout team" -c user.email="checkout@starterkit.local" commit -q -m "$name"
    git push -q "http://$user:$password@${GIT_URL#http://}/$repo.git" main
  )
  rm -rf "$work"
  echo "Sample repository: $GIT_URL/$repo"
done
