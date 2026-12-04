.DEFAULT_GOAL := help
SHELL := /usr/bin/env bash
PYTHON ?= python3

help: ## Show the available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  \033[1m%-12s\033[0m %s\n", $$1, $$2}'

up: ## Create the local platform (k3d, Crossplane, Kyverno, MCP server, console, portal)
	@deploy/local/up.sh

down: ## Delete the local platform
	@deploy/local/down.sh

aws-up: ## Create the platform on AWS for a demo (AWS credentials in environment variables)
	@deploy/aws/up.sh

info: ## Show where to open the platform, who to sign in as (with passwords) and how to connect agents
	@deploy/summary.sh

aws-down: ## Delete the platform on AWS
	@deploy/aws/down.sh

demo-developer: ## Act 1: a developer requests an environment and deploys a service
	kubectl apply -f demo/manifests/developer/environment.yaml
	kubectl wait environments.platform.starterkit.dev/payments-dev --for=condition=Ready --timeout=120s
	kubectl apply -f demo/manifests/developer/service.yaml
	kubectl get environments.platform.starterkit.dev,springservices.platform.starterkit.dev,apps.platform.starterkit.dev -A

demo-agent: ## Act 2 without an AI agent: a scripted agent talks to the MCP server
	kubectl -n platform-system exec deploy/platform-mcp -- python -m platform_mcp.simulate_agent

demo-reset: ## Back to a clean state before the next demo
	@demo/scripts/reset.sh

status: ## Show environments, services and pending approvals
	@kubectl get environments.platform.starterkit.dev
	@kubectl get springservices.platform.starterkit.dev -A
	@kubectl get apps.platform.starterkit.dev -A
	@kubectl -n platform-system get configmaps -l platform.starterkit.dev/approval-request \
	  -L platform.starterkit.dev/approval-status

shop-up: ## Demo shop: environment shop and its 8 repositories (pipelines build, Argo CD deploys)
	@demo/scripts/shop.sh up

shop-status: ## Demo shop: what runs in env-shop
	@demo/scripts/shop.sh status

shop-break: ## Demo shop: take a piece down, e.g. make shop-break PIECE=shop-kafka
	@demo/scripts/shop.sh break $(PIECE)

shop-fix: ## Demo shop: bring a piece back (PIECE=all for every piece)
	@demo/scripts/shop.sh fix $(or $(PIECE),all)

shop-open: ## Demo shop: open the web on http://localhost:4200
	@demo/scripts/shop.sh open

shop-down: ## Demo shop: delete its repositories and its environment
	@demo/scripts/shop.sh down

graph-ui: ## Relation graph: FalkorDB browser on http://localhost:3001 (graph platform)
	@echo "FalkorDB browser: http://localhost:3001 (connect to localhost:6379, graph platform)"
	@kubectl -n platform-system port-forward svc/falkordb 3001:3000

capability: ## Check a platform capability, e.g. make capability NAME=postgres-database
	@platform/capabilities/tools/check.sh $(NAME)

policies: ## Run the policy tests of the guardrails for humans and agents (needs the kyverno CLI)
	@kyverno test platform/governance/policies/tests --remove-color

capabilities: ## List the platform capabilities installed in the cluster
	@kubectl get xrd -l platform.starterkit.dev/capability \
	  -L platform.starterkit.dev/capability

sonar-up: ## Reapply SonarQube manifests (it is installed by default with make up / make aws-up)
	@platform/capabilities/quality/runtime/install.sh

sonar-down: ## Remove SonarQube and its data from the current cluster
	@kubectl delete -f platform/capabilities/quality/runtime/sonarqube.yaml --ignore-not-found
	@kubectl delete namespace quality --ignore-not-found
	@kubectl -n platform-system delete secret sonar-pipeline-auth sonar-admin-auth --ignore-not-found

demo-quality: ## Demonstrate an ArchUnit violation failing and its correction passing
	@python3 platform/capabilities/quality/runtime/demo.py

demo-spring-e2e: ## Run discount-service black-box acceptance checks in an ephemeral environment
	@demo/scripts/quality-gated-spring-e2e.sh $(or $(SERVICE),discount-service) $(ENVIRONMENT)

test: ## Run the unit tests of the platform API, MCP server, console, relation graph, platform agents and capability tools
	$(PYTHON) -m pytest -q platform/capabilities/api/tests
	$(PYTHON) -m pytest -q platform/access/mcp/tests
	$(PYTHON) -m pytest -q platform/access/cli/tests
	$(PYTHON) -m pytest -q platform/cognitive/relation-graph/tests
	$(PYTHON) -m pytest -q platform/capabilities/tools/tests
	$(PYTHON) -m pytest -q platform/capabilities/quality/runtime/tests
	PYTHONPATH=platform/capabilities/agents/runner $(PYTHON) -m pytest -q platform/capabilities/agents/runner/tests
	PYTHONPATH=platform/capabilities/golden-paths/api-mcp-adapter/skeleton $(PYTHON) -m pytest -q platform/capabilities/golden-paths/api-mcp-adapter/skeleton/tests demo/tests

.PHONY: help up down aws-up aws-down info demo-developer demo-agent demo-reset status capability policies capabilities sonar-up sonar-down demo-quality demo-spring-e2e test shop-up shop-status shop-break shop-fix shop-open shop-down graph-ui
