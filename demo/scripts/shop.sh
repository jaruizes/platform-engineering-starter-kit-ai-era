#!/usr/bin/env bash
# The demo shop (demo/shop) for the act "what breaks if X fails".
#
#   shop.sh up            environment shop, its repositories in the Git server
#                         (their pipelines build the images, Argo CD deploys them)
#   shop.sh status        what runs in env-shop
#   shop.sh break PIECE   take a piece down: shop-orders, shop-payments-db, shop-kafka...
#   shop.sh fix PIECE     bring it back (fix all: every piece)
#   shop.sh open          port-forward the web (http://localhost:4200)
#   shop.sh down          delete the environment and the repositories
#
# A piece is taken down for real: its composite resource is paused (so
# Crossplane does not bring it back) and its Deployment scaled to zero. The
# relation graph then sees it down in the live state of the environment.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
NS=env-shop
PIECES=(shop-web shop-bff shop-orders shop-inventory shop-payments shop-shipments shop-notifications
        shop-orders-db shop-inventory-db shop-payments-db shop-shipments-db shop-notifications-db shop-kafka)

# piece -> "<composite resource kind> <its name> <its Deployment>"
resolve() {
  case "$1" in
    shop-kafka|kafka) echo "messagebrokers.platform.starterkit.dev shop shop-kafka" ;;
    shop-web)         echo "apps.platform.starterkit.dev shop-web shop-web" ;;
    shop-*-db)        echo "postgresdatabases.platform.starterkit.dev $1 $1-postgres" ;;
    shop-*)           echo "springservices.platform.starterkit.dev $1 $1" ;;
    *) echo "Unknown piece '$1'. Pieces: ${PIECES[*]}" >&2; return 1 ;;
  esac
}

# The Git server: localhost:3000 with make up; otherwise (make aws-up) through
# a port-forward, like deploy/install.sh does.
forward=""
trap '[[ -n "$forward" ]] && kill "$forward" 2>/dev/null || true' EXIT
git_server() {
  if [[ -z "${GIT_URL:-}" ]]; then
    if curl -fsS -o /dev/null --max-time 3 http://localhost:3000/api/v1/version 2>/dev/null; then
      export GIT_URL=http://localhost:3000
    else
      kubectl -n platform-system port-forward svc/gitea 13000:3000 >/dev/null 2>&1 &
      forward=$!
      export GIT_URL=http://localhost:13000
      for _ in $(seq 1 30); do curl -fsS -o /dev/null --max-time 2 "$GIT_URL/api/v1/version" 2>/dev/null && break; sleep 1; done
    fi
  fi
}

up() {
  echo "▶ Environment shop (team checkout, large, 72 h)"
  kubectl apply -f "$ROOT/demo/shop/environment.yaml"
  kubectl wait environments.platform.starterkit.dev/shop --for=condition=Ready --timeout=180s
  # Approved exception to GR-2 of postgres-database: five services, five databases.
  kubectl label namespace "$NS" platform.starterkit.dev/database-budget=5 --overwrite
  echo "▶ Repositories of the shop in the Git server (platform/shop-*)"
  git_server
  SAMPLES=demo/shop "$ROOT/platform/capabilities/delivery/git-server/seed-sample-repos.sh" "$@"
  cat <<'MSG'

The pipelines of the repositories now build and check each image (Gitea
Actions, a few minutes each) and Argo CD applies their deploy/ folders to
env-shop: the Kafka and the databases first, the services when their image
is ready. Follow it with:

  make shop-status          # until every piece is 1/1
  platformctl graph --sync  # the relation graph reads the new repositories now
MSG
}

status() {
  kubectl get springservices.platform.starterkit.dev,apps.platform.starterkit.dev,postgresdatabases.platform.starterkit.dev,messagebrokers.platform.starterkit.dev -n "$NS" 2>/dev/null || true
  echo
  kubectl get deployments -n "$NS" -o custom-columns='PIECE:.metadata.name,READY:.status.readyReplicas,WANTED:.spec.replicas'
}

break_piece() {
  read -r kind name deployment < <(resolve "$1")
  kubectl -n "$NS" annotate "$kind" "$name" crossplane.io/paused=true --overwrite >/dev/null
  kubectl -n "$NS" scale "deployment/$deployment" --replicas=0
  echo "✗ $1 is down. Ask the platform:"
  echo "    platformctl impact $1        # what breaks, and who to call"
  echo "    platformctl diagnose Comprar # or the feature that gives errors"
}

fix_piece() {
  local pieces=("$1")
  [[ "$1" == all ]] && pieces=("${PIECES[@]}")
  for piece in "${pieces[@]}"; do
    read -r kind name deployment < <(resolve "$piece")
    kubectl -n "$NS" scale "deployment/$deployment" --replicas=1 >/dev/null 2>&1 || true
    kubectl -n "$NS" annotate "$kind" "$name" crossplane.io/paused- >/dev/null 2>&1 || true
  done
  kubectl -n "$NS" rollout status "deployment/$([[ "$1" == all ]] && echo shop-bff || resolve "$1" | cut -d' ' -f3)" --timeout=180s
  echo "✓ $1 is back"
}

case "${1:-}" in
  up) shift; up "$@" ;;
  status) status ;;
  break) break_piece "${2:?usage: shop.sh break <piece> (${PIECES[*]})}" ;;
  fix) fix_piece "${2:?usage: shop.sh fix <piece>|all}" ;;
  open) echo "The shop: http://localhost:4200"; kubectl -n "$NS" port-forward svc/shop-web 4200:80 ;;
  down)
    # The repositories first: Argo CD deletes what each one deployed.
    git_server
    user="$(kubectl -n platform-system get secret gitea-admin -o jsonpath='{.data.username}' | base64 -d)"
    password="$(kubectl -n platform-system get secret gitea-admin -o jsonpath='{.data.password}' | base64 -d)"
    for source in "$ROOT"/demo/shop/*/; do
      curl -fsS -u "$user:$password" -X DELETE "$GIT_URL/api/v1/repos/platform/$(basename "$source")" >/dev/null 2>&1 \
        && echo "Deleted platform/$(basename "$source")" || true
    done
    kubectl delete -f "$ROOT/demo/shop/environment.yaml" --ignore-not-found --wait=false
    ;;
  *) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
