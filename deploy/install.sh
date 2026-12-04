#!/usr/bin/env bash
# Installs the platform on the cluster of the current kubectl context:
# Crossplane v2, Kyverno, Golden Paths, policies, capabilities, identity
# (Keycloak), platform API, platform MCP server, console, Git server, delivery
# pipeline (Gitea Actions runner and Argo CD) and developer portal.
#
# The same for every way of running the kit. deploy/local/up.sh runs it on
# a k3d cluster and deploy/aws/up.sh on Amazon EKS, with these settings:
#
#   PUBLIC_HOST, PUBLIC_SCHEME  where people and agents reach the platform
#                               (default localhost and http). Every
#                               http://localhost:<port> in the manifests and
#                               in the portal configuration becomes
#                               PUBLIC_SCHEME://PUBLIC_HOST:<port>.
#   IMAGE_REGISTRY              push the images there (with IMAGE_PLATFORM,
#                               e.g. linux/arm64) instead of importing them
#                               into the k3d cluster CLUSTER_NAME.
#   PORTAL_MCP_TOKEN            token agents use for the portal MCP server.
#   DEMO_PASSWORD               password of the sample people in Keycloak
#                               (platform/access/identity/organization.yaml).
#                               Default "demo" on localhost.
#   PLATFORM_CA_FILE            CA the pods must trust to reach PUBLIC_HOST.
#   GIT_URL                     where this script reaches the Git server
#                               (default http://localhost:3000).
#   SERVICE_IMAGE_REPOSITORY    where pipelines push service images, with
#                               JIB_FLAGS (default: a registry in the cluster).
#   PORTAL=false                skips the portal. Every capability keeps working
#                               through the platform API, the MCP server and the CLI.
#   DELIVERY=false              skips the pipelines and Argo CD.
#   BRANDING_DIR                logos, title and texts of the portal.
#   ANTHROPIC_API_KEY           model access of the platform agents (secret
#                               platform-agents-model). Without it the agents
#                               are offered but their tasks fail and say so.
#                               On AWS, AGENTS_MODEL_PROVIDER=bedrock uses
#                               Amazon Bedrock instead (see the agents README).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/deploy/local/versions.env"

# Overridable for mirrors or air-gapped setups.
CROSSPLANE_CHART="${CROSSPLANE_CHART:-crossplane-stable/crossplane}"
KYVERNO_CHART="${KYVERNO_CHART:-kyverno/kyverno}"
FUNCTION_REGISTRY="${FUNCTION_REGISTRY:-xpkg.crossplane.io}"
MCP_IMAGE="${MCP_IMAGE:-platform-starter-kit/platform-mcp:dev}"
API_IMAGE="${API_IMAGE:-platform-starter-kit/platform-api:dev}"
PORTAL_IMAGE="${PORTAL_IMAGE:-platform-starter-kit/portal:dev}"
RUNNER_IMAGE="${RUNNER_IMAGE:-platform-starter-kit/ci-runner:dev}"
AGENT_IMAGE="${AGENT_IMAGE:-platform-starter-kit/platform-agent:dev}"
PORTAL="${PORTAL:-true}"
DELIVERY="${DELIVERY:-true}"
ARGOCD_CHART="${ARGOCD_CHART:-argo/argo-cd}"
SERVICE_IMAGE_REPOSITORY="${SERVICE_IMAGE_REPOSITORY:-}"
JIB_FLAGS="${JIB_FLAGS:-}"
BRANDING_DIR="${BRANDING_DIR:-$ROOT/platform/access/portal/branding}"
PUBLIC_HOST="${PUBLIC_HOST:-localhost}"
PUBLIC_SCHEME="${PUBLIC_SCHEME:-http}"
IMAGE_REGISTRY="${IMAGE_REGISTRY:-}"
IMAGE_PLATFORM="${IMAGE_PLATFORM:-}"
# Local demo only: on localhost these are not secrets.
PORTAL_MCP_TOKEN="${PORTAL_MCP_TOKEN:-platform-starter-kit-local-demo}"
DEMO_PASSWORD="${DEMO_PASSWORD:-demo}"
PLATFORM_CA_FILE="${PLATFORM_CA_FILE:-}"

step() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
public_url() { echo "$PUBLIC_SCHEME://$PUBLIC_HOST:$1"; }

if [[ "$CROSSPLANE_CHART" == crossplane-stable/* || "$KYVERNO_CHART" == kyverno/* ]]; then
  step "Adding Helm repositories"
  helm repo add crossplane-stable https://charts.crossplane.io/stable --force-update >/dev/null
  helm repo add kyverno https://kyverno.github.io/kyverno --force-update >/dev/null
fi
if [[ "$DELIVERY" == "true" && "$ARGOCD_CHART" == argo/* ]]; then
  helm repo add argo https://argoproj.github.io/argo-helm --force-update >/dev/null
fi
if [[ "$CROSSPLANE_CHART" == crossplane-stable/* || "$KYVERNO_CHART" == kyverno/* || "$ARGOCD_CHART" == argo/* ]]; then
  helm repo update >/dev/null
fi

step "Installing Crossplane $CROSSPLANE_VERSION"
helm upgrade --install crossplane "$CROSSPLANE_CHART" --version "$CROSSPLANE_VERSION" \
  --namespace crossplane-system --create-namespace --wait ${CROSSPLANE_HELM_ARGS:-}

step "Installing Kyverno (chart $KYVERNO_CHART_VERSION)"
# The CRD watcher lets Kyverno enforce a new capability's guardrails as soon
# as it is installed, instead of after its next 15-minute resync.
helm upgrade --install kyverno "$KYVERNO_CHART" --version "$KYVERNO_CHART_VERSION" \
  --namespace kyverno --create-namespace --wait \
  --set admissionController.crdWatcher=true ${KYVERNO_HELM_ARGS:-}

step "Installing composition functions"
kubectl apply -f "$ROOT/platform/integrations/crossplane/rbac.yaml"
sed -e "s|xpkg.crossplane.io|$FUNCTION_REGISTRY|" \
    -e "s|\${FUNCTION_GO_TEMPLATING_VERSION}|$FUNCTION_GO_TEMPLATING_VERSION|" \
    "$ROOT/platform/integrations/crossplane/functions.yaml" | kubectl apply -f -
kubectl wait function.pkg.crossplane.io --all --for=condition=Healthy --timeout=300s

step "Installing Golden Paths"
kubectl apply -f "$ROOT/platform/capabilities/infrastructure/environments/definition.yaml" \
  -f "$ROOT/platform/capabilities/golden-paths/spring-service/runtime/definition.yaml" \
  -f "$ROOT/platform/capabilities/golden-paths/angular-app/runtime/definition.yaml"
kubectl wait xrd --all --for=condition=Established --timeout=120s
kubectl apply -f "$ROOT/platform/capabilities/infrastructure/environments/composition.yaml" \
  -f "$ROOT/platform/capabilities/golden-paths/spring-service/runtime/composition.yaml" \
  -f "$ROOT/platform/capabilities/golden-paths/angular-app/runtime/composition.yaml"

step "Installing guardrails (policies for humans and agents)"
kubectl apply -f "$ROOT/platform/governance/policies/"

step "Installing platform capabilities (platform/capabilities/)"
"$ROOT/platform/capabilities/tools/install.sh"

"$ROOT/platform/capabilities/quality/runtime/install.sh"

# Builds an image and makes it available to the cluster: pushed to
# IMAGE_REGISTRY, or imported into k3d. No provenance attestations: with
# Docker Desktop's containerd image store they break 'k3d image import'.
# Each build gets its own tag so pods always roll. Prints the tag.
load_image() {
  local image="$1" context="$2" build_args="${3:-}" flags="" id tagged node
  if [[ -n "$IMAGE_REGISTRY" ]]; then
    tagged="$IMAGE_REGISTRY/$(basename "${image%:*}"):$(date +%Y%m%d%H%M%S)"
    # A failed push must stop the installation: otherwise the pods point to
    # an image that is not in the registry and wait forever to pull it.
    docker buildx build --provenance=false --sbom=false ${IMAGE_PLATFORM:+--platform "$IMAGE_PLATFORM"} \
      -t "$tagged" $build_args --push "$context" >&2 \
      || { echo "Could not build or push $tagged (does its repository exist in the registry?)" >&2; return 1; }
    echo "$tagged"
    return
  fi
  if docker buildx version >/dev/null 2>&1; then
    flags="--provenance=false --sbom=false"
  fi
  docker build $flags -t "$image" $build_args "$context" >&2
  id="$(docker image inspect --format '{{.Id}}' "$image")"
  tagged="${image%:*}:${id:7:12}"
  docker tag "$image" "$tagged"
  k3d image import "$tagged" --cluster "$CLUSTER_NAME" >&2
  node="k3d-$CLUSTER_NAME-server-0"
  if ! docker exec "$node" crictl inspecti "$tagged" >/dev/null 2>&1; then
    echo "The image did not reach the cluster, loading it directly into $node." >&2
    docker save "$tagged" | docker exec -i "$node" ctr -n k8s.io images import - >&2
  fi
  echo "$tagged"
}

# The manifests use the local addresses. Off localhost, they become the
# public ones, and the images come from the registry.
publish() {
  if [[ "$PUBLIC_HOST" == localhost && "$PUBLIC_SCHEME" == http ]]; then
    cat
  else
    sed -e "s|http://localhost:|$PUBLIC_SCHEME://$PUBLIC_HOST:|g" \
        -e "s|value: localhost\$|value: $PUBLIC_HOST|" \
        -e "s|value: \"localhost:\*,|value: \"$PUBLIC_HOST:*,localhost:*,|"
  fi | if [[ -n "$IMAGE_REGISTRY" ]]; then sed 's|imagePullPolicy: Never|imagePullPolicy: IfNotPresent|'; else cat; fi
}

# Applies the manifests in a folder with the given image.
deploy() {
  local dir="$1" placeholder="$2" image="$3"
  for manifest in "$dir"/*.yaml; do echo "---"; cat "$manifest"; done \
    | sed "s|image: $placeholder|image: $image|" | publish \
    | kubectl apply -f -
}

secret() {
  kubectl -n platform-system create secret generic "$1" "${@:2}" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
}

diagnose() {
  echo
  echo "The $1 did not start. This is what the cluster says:"
  kubectl -n platform-system get pods -l "app.kubernetes.io/name=$1" -o wide || true
  kubectl -n platform-system describe pods -l "app.kubernetes.io/name=$1" | sed -n '/^Events:/,$p' || true
  kubectl -n platform-system logs "deployment/$1" --tail=30 || true
  exit 1
}

step "Creating the token of the portal MCP server and the identity secrets"
kubectl apply -f "$ROOT/platform/access/mcp/deploy/00-namespace.yaml"
secret portal-mcp-token --from-literal=token="$PORTAL_MCP_TOKEN"
# No shared tokens for the platform: every channel sends the token of whoever acts.
kubectl -n platform-system delete secret platform-mcp-token platform-api-token --ignore-not-found >/dev/null
random() { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c "$1"; }
# Keycloak: its administrator, the sample people, the portal's client and the
# autonomous agents' clients.
if ! kubectl -n platform-system get secret keycloak-admin >/dev/null 2>&1; then
  secret keycloak-admin --from-literal=password="$(random 20)"
fi
secret identity-demo --from-literal=password="$DEMO_PASSWORD"
# Signs the tokens with which the portal follows an agent task it started.
if ! kubectl -n platform-system get secret platform-api-follow >/dev/null 2>&1; then
  secret platform-api-follow --from-literal=secret="$(random 48)"
fi
# The portal's session secret, for the OIDC sign-in.
if ! kubectl -n platform-system get secret portal-session >/dev/null 2>&1; then
  secret portal-session --from-literal=secret="$(random 32)"
fi
for client in portal-oidc ci-agent capability-tests; do
  if ! kubectl -n platform-system get secret "$client-client" >/dev/null 2>&1; then
    secret "$client-client" --from-literal=secret="$(random 32)"
  fi
done
# The Git server's accounts and the registration token of the pipeline runner.
if ! kubectl -n platform-system get secret gitea-admin >/dev/null 2>&1; then
  secret gitea-admin --from-literal=username=platform-admin --from-literal=password="$(random 20)"
fi
if ! kubectl -n platform-system get secret gitea-developer >/dev/null 2>&1; then
  secret gitea-developer --from-literal=username=developer --from-literal=password="$(random 20)"
fi
if ! kubectl -n platform-system get secret gitea-runner-token >/dev/null 2>&1; then
  secret gitea-runner-token --from-literal=token="$(random 40)"
fi
if [[ -n "$PLATFORM_CA_FILE" ]]; then
  # The pods that call PUBLIC_HOST trust its certificate.
  kubectl -n platform-system create configmap platform-ca --from-file=ca.crt="$PLATFORM_CA_FILE" \
    --dry-run=client -o yaml | kubectl apply -f - >/dev/null
fi

step "Deploying identity (Keycloak $KEYCLOAK_VERSION, realm platform): people, teams and agents"
kubectl -n platform-system create configmap keycloak-realm \
  --from-file=platform-realm.json="$ROOT/platform/access/identity/realm/platform-realm.json" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
# Its sign-in window in the look of the portal branding (logo, colors, texts).
[[ -f "$BRANDING_DIR/branding.yaml" ]] || { echo "No branding.yaml in BRANDING_DIR=$BRANDING_DIR" >&2; exit 1; }
THEME_DIR="$(mktemp -d)"
"$ROOT/platform/access/identity/theme/build.sh" "$BRANDING_DIR" "$THEME_DIR"
kubectl -n platform-system create configmap keycloak-theme \
  --from-file="$THEME_DIR/theme.properties" --from-file="$THEME_DIR/messages_en.properties" \
  --from-file="$THEME_DIR/messages_es.properties" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
kubectl -n platform-system create configmap keycloak-theme-resources --from-file="$THEME_DIR/resources" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
rm -rf "$THEME_DIR"
sed "s|\${KEYCLOAK_VERSION}|$KEYCLOAK_VERSION|" "$ROOT/platform/access/identity/deploy/keycloak.yaml" | publish \
  | kubectl apply -f -
# A new realm file and a new theme are read on the next start.
kubectl -n platform-system rollout restart deployment/keycloak >/dev/null
kubectl -n platform-system rollout status deployment/keycloak --timeout=300s || diagnose keycloak

step "Deploying the relation graph (FalkorDB): what depends on what, for every channel"
sed "s|\${FALKORDB_VERSION}|$FALKORDB_VERSION|" "$ROOT/platform/cognitive/relation-graph/deploy/falkordb.yaml" \
  | kubectl apply -f -
kubectl -n platform-system rollout status deployment/falkordb --timeout=180s || diagnose falkordb

step "Building and deploying the platform API (every capability, authorized) and the console"
IMAGE="$(load_image "$API_IMAGE" "$ROOT/platform/capabilities/api" "--build-context golden-paths=$ROOT/platform/capabilities/golden-paths --build-context schema=$ROOT/platform/capabilities/schema --build-context agents=$ROOT/platform/capabilities/agents --build-context standards=$ROOT/platform/cognitive/knowledge/standards --build-context relation-graph=$ROOT/platform/cognitive/relation-graph ${API_BUILD_ARGS:-}")"
# Where the platform agents run, and the runner image their tasks use.
kubectl apply -f "$ROOT/platform/capabilities/agents/deploy/agents.yaml"
AGENT_TAG="$(load_image "$AGENT_IMAGE" "$ROOT/platform/capabilities/agents/runner" "--build-context agents=$ROOT/platform/capabilities/agents ${AGENT_BUILD_ARGS:-}")"
if [[ -n "${ANTHROPIC_API_KEY:-}" ]]; then
  kubectl -n platform-agents create secret generic platform-agents-model \
    --from-literal=ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
elif [[ "${AGENTS_MODEL_PROVIDER:-}" == bedrock ]]; then
  kubectl -n platform-agents create secret generic platform-agents-model \
    --from-literal=MODEL_PROVIDER=bedrock --from-literal=AWS_REGION="${AWS_REGION:-eu-west-1}" \
    --dry-run=client -o yaml | kubectl apply -f - >/dev/null
elif ! kubectl -n platform-agents get secret platform-agents-model >/dev/null 2>&1; then
  echo "No ANTHROPIC_API_KEY: the platform agents are offered, but their tasks fail until there is model access"
  echo "(the summary at the end says how)."
fi
# The platform assistant (platformctl ask/chat) runs in the platform API with
# the same model access: a copy of the secret in platform-system.
if kubectl -n platform-agents get secret platform-agents-model >/dev/null 2>&1; then
  kubectl -n platform-agents get secret platform-agents-model -o json | python3 -c '
import json, sys
s = json.load(sys.stdin)
print(json.dumps({"apiVersion": "v1", "kind": "Secret", "type": s.get("type", "Opaque"),
                  "metadata": {"name": s["metadata"]["name"]}, "data": s.get("data", {})}))' \
    | kubectl -n platform-system apply -f - >/dev/null
fi
deploy "$ROOT/platform/capabilities/api/deploy" platform-starter-kit/platform-api:dev "$IMAGE"
kubectl -n platform-system set env deployment/platform-api AGENT_IMAGE="$AGENT_TAG" \
  AGENT_IMAGE_PULL_POLICY="$( [[ -n "$IMAGE_REGISTRY" ]] && echo IfNotPresent || echo Never )" >/dev/null
kubectl -n platform-system rollout status deployment/platform-api --timeout=180s || diagnose platform-api
kubectl -n platform-system rollout status deployment/platform-console --timeout=180s || diagnose platform-console

step "Building and deploying the platform MCP server (OAuth with Keycloak)"
IMAGE="$(load_image "$MCP_IMAGE" "$ROOT/platform/access/mcp" "${MCP_BUILD_ARGS:-}")"
deploy "$ROOT/platform/access/mcp/deploy" platform-starter-kit/platform-mcp:dev "$IMAGE"
kubectl -n platform-system rollout status deployment/platform-mcp --timeout=180s || diagnose platform-mcp

# The platform's Git provider: code Golden Paths create repositories there,
# with or without the portal.
step "Deploying the Git server (Gitea): service repositories, their pipelines and the platform repository"
publish < "$ROOT/platform/capabilities/delivery/git-server/gitea.yaml" | kubectl apply -f -
kubectl -n platform-system rollout status deployment/gitea --timeout=180s || diagnose gitea
# Off localhost, this script reaches the Git server through a port-forward.
forward=""
if [[ -z "${GIT_URL:-}" && "$PUBLIC_HOST" != localhost ]]; then
  kubectl -n platform-system port-forward svc/gitea 13000:3000 >/dev/null 2>&1 &
  forward=$!
  export GIT_URL=http://localhost:13000
  sleep 2
fi
# Where the platform proposes new capabilities as pull requests.
"$ROOT/platform/capabilities/delivery/git-server/seed-platform-repo.sh"
# The account people and agents push service changes with.
"$ROOT/platform/capabilities/delivery/git-server/create-developer.sh"
# The platform agents' own accounts, and the sample repositories to try them on.
"$ROOT/platform/capabilities/agents/deploy/create-agent-accounts.sh"
"$ROOT/platform/capabilities/delivery/git-server/seed-sample-repos.sh"

if [[ "$DELIVERY" == "true" ]]; then
  step "Installing the delivery pipeline: Gitea Actions runner and service image registry"
  if [[ -z "$SERVICE_IMAGE_REPOSITORY" ]]; then
    kubectl apply -f "$ROOT/platform/capabilities/delivery/registry.yaml"
    kubectl -n platform-system rollout status deployment/service-images --timeout=120s || diagnose service-images
    SERVICE_IMAGE_REPOSITORY=10.43.0.200:5000/services
    JIB_FLAGS="${JIB_FLAGS:--Djib.allowInsecureRegistries=true}"
  fi
  # What the pipelines of every service repository read (vars.* in .gitea/workflows).
  "$ROOT/platform/capabilities/delivery/set-pipeline-variables.sh" \
    PLATFORM_GIT_HOST=gitea.platform-system.svc:3000 \
    SERVICE_IMAGE_REPOSITORY="$SERVICE_IMAGE_REPOSITORY" \
    JIB_FLAGS="$JIB_FLAGS"
  IMAGE="$(load_image "$RUNNER_IMAGE" "$ROOT/platform/capabilities/delivery/runner" "${RUNNER_BUILD_ARGS:-}")"
  deploy "$ROOT/platform/capabilities/delivery/deploy" platform-starter-kit/ci-runner:dev "$IMAGE"
  kubectl -n platform-system rollout status deployment/platform-ci-runner --timeout=180s || diagnose platform-ci-runner

  step "Installing Argo CD (chart $ARGOCD_CHART_VERSION): GitOps for the service repositories"
  helm upgrade --install argocd "$ARGOCD_CHART" --version "$ARGOCD_CHART_VERSION" \
    --namespace argocd --create-namespace --wait --timeout 10m \
    -f "$ROOT/platform/capabilities/delivery/argocd/values.yaml" ${ARGOCD_HELM_ARGS:-} || {
    echo "Argo CD did not start. This is what the cluster says:"
    kubectl -n argocd get pods -o wide || true
    kubectl -n argocd get events --sort-by=.lastTimestamp | tail -30 || true
    exit 1
  }
  kubectl apply -f "$ROOT/platform/capabilities/delivery/argocd/services.yaml"
fi
if [[ -n "$forward" ]]; then kill "$forward" 2>/dev/null || true; unset GIT_URL; fi

if [[ "$PORTAL" == "true" ]]; then
  step "Building and deploying the developer portal (Backstage, the first build takes several minutes)"
  [[ -f "$BRANDING_DIR/branding.yaml" ]] || { echo "No branding.yaml in BRANDING_DIR=$BRANDING_DIR" >&2; exit 1; }
  BRANDING_DIR="$(cd "$BRANDING_DIR" && pwd)"
  echo "Branding: $BRANDING_DIR"
  IMAGE="$(load_image "$PORTAL_IMAGE" "$ROOT/platform/access/portal" "--build-context standards=$ROOT/platform/cognitive/knowledge/standards --build-context capabilities=$ROOT/platform/capabilities --build-context spring-service=$ROOT/platform/capabilities/golden-paths/spring-service --build-context angular-app=$ROOT/platform/capabilities/golden-paths/angular-app --build-context api-mcp-adapter=$ROOT/platform/capabilities/golden-paths/api-mcp-adapter --build-context branding=$BRANDING_DIR ${PORTAL_BUILD_ARGS:-}")"
  deploy "$ROOT/platform/access/portal/deploy" platform-starter-kit/portal:dev "$IMAGE"
  kubectl -n platform-system rollout status deployment/portal --timeout=300s || diagnose portal
fi

# Where people and agents reach the platform: deploy/summary.sh (make info) reads it.
kubectl -n platform-system create configmap platform-access --from-literal=baseUrl="$PUBLIC_SCHEME://$PUBLIC_HOST" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
