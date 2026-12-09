"""HTTP server of the platform API.

    GET    /v1/me                                       who the token says you are
    GET    /v1/offering                                 Golden Paths and capabilities (for agents)
    GET    /v1/golden-paths                             code Golden Paths and their parameters
    POST   /v1/golden-paths/{name}/repositories         {"parameters": {...}}
    POST   /v1/capability-proposals                     {"definition": {...}, "requesterName": "..."}
    GET    /v1/environments[?team=]                     only those of your teams
    POST   /v1/environments                             {"team", "name", "purpose", "size", "ttlHours"}
    GET    /v1/environments/{name}
    DELETE /v1/environments/{name}
    POST   /v1/environments/{name}/services             {"name", "image", "replicas"}
    GET    /v1/environments/{env}/services/{name}/status[?kind=App]
    GET    /v1/services/{name}/quality
    GET    /v1/services/{name}/supply-chain             SBOM and known vulnerabilities of main
    GET    /v1/components?name=[&version=]              which services of your teams use a library
    POST   /v1/capabilities/{capability}/requests       {"name", "environment", "parameters"}
    GET    /v1/capabilities/{capability}/requests/{name}[?environment=]
    GET    /v1/approvals[?status=pending]                those of your teams, with canDecide
    GET    /v1/approvals/{id}
    POST   /v1/approvals/{id}/decision                  {"decision": "approve"|"reject", "note"}
    GET    /v1/overview                                 the AI Platform page, for your teams
    GET    /v1/agents                                   platform agents: what they do, parameters, guardrails
    POST   /v1/agents/{name}/tasks                      {"parameters": {"repository": ..., ...}}
    GET    /v1/agent-tasks[?agent=]                     tasks of your teams' repositories
    GET    /v1/agent-tasks/{task}                       status and result: pull request or review
    GET    /v1/agent-tasks/{task}/follow                the same with X-Follow-Token (from starting it), no token
    GET    /v1/relation-graph[?sync=true]                the relation graph: pieces, features, backend
    GET    /v1/relation-graph/impact?name=               what breaks if it fails, and who owns it
    GET    /v1/relation-graph/needs?name=                what a feature or component needs
    GET    /v1/relation-graph/diagnosis?name=[&environment=]   what could be failing, with live state
    GET    /v1/relation-graph/search?q=                  pieces by what they mean
    GET    /v1/relation-graph/pieces/{name}              one piece and its direct relations
    POST   /v1/assistant                                {"messages": [...], "decisions": {id: bool}}: a stream
                                                        of JSON lines (assistant.py), for people

Every request carries a Keycloak access token (Authorization: Bearer). The
platform API validates it, builds the identity (identity.py) and authorizes
the operation (authorization.py). The portal sends the signed-in person's
token, like the CLI; there is no channel token.
"""

from __future__ import annotations

import json
import os
from typing import Any

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, StreamingResponse
from starlette.routing import Route

from . import agents, assistant as platform_assistant, golden_paths, kube, proposals
from .git_server import GitServer, GitServerError, RepositoryExists
from .identity import Authenticator, TokenVerifier, Unauthenticated
from .service import Conflict, Forbidden, NotFound, Platform


def default_platform() -> Platform:
    from . import cluster, delivery, quality

    git = GitServer.from_environment()
    four_eyes = os.environ.get("APPROVALS_FOUR_EYES", "true").lower() not in ("false", "0", "no")
    return Platform(
        git=git,
        state=golden_paths.State(kube.environment_exists, kube.spring_service_exists),
        record=cluster.record,
        catalog=golden_paths.catalog(),
        cluster=cluster,
        delivery=delivery,
        quality=quality,
        four_eyes=four_eyes,
        agents=agents.catalog(),
        relations=default_relation_graph(git),
    )


def default_relation_graph(git: GitServer) -> Any:
    """The relation graph of the cognitive layer, fed from the catalog-info.yaml of every repository
    (platform/cognitive/relation-graph). In FalkorDB with FALKORDB_URL; in memory without it."""
    from relation_graph import RelationGraph

    return RelationGraph(source=git.catalog_documents)


def default_authenticator() -> Authenticator:
    return Authenticator(TokenVerifier.from_environment())


def create_app(platform: Platform, authenticator: Authenticator,
               assistant: "platform_assistant.Assistant | None" = None) -> Starlette:
    assistant = assistant or platform_assistant.Assistant(platform)

    async def body(request: Request) -> dict[str, Any]:
        try:
            data = await request.json()
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise golden_paths.InvalidRequest("The body must be a JSON object.")
        return data

    def handle(operation, status: int = 200, public: bool = False):
        async def endpoint(request: Request) -> JSONResponse:
            try:
                identity = None if public else authenticator.identify(request.headers)
            except Unauthenticated as missing:
                return JSONResponse({"error": str(missing)}, status_code=401,
                                    headers={"WWW-Authenticate": 'Bearer realm="platform"'})
            try:
                return JSONResponse(await operation(request, identity), status_code=status)
            except proposals.InvalidDefinition as invalid:
                return JSONResponse({"error": str(invalid), "errors": invalid.errors}, status_code=422)
            except (golden_paths.InvalidRequest, ValueError) as invalid:
                return JSONResponse({"error": str(invalid)}, status_code=422)
            except Forbidden as forbidden:
                return JSONResponse({"error": str(forbidden)}, status_code=403)
            except NotFound as missing:
                return JSONResponse({"error": str(missing)}, status_code=404)
            except Conflict as conflict:
                return JSONResponse({"error": str(conflict)}, status_code=409)
            except RepositoryExists as exists:
                return JSONResponse({"error": str(exists)}, status_code=409)
            except GitServerError as failed:
                return JSONResponse({"error": str(failed)}, status_code=502)
        return endpoint

    def call(method, *args, **kwargs):
        # Kubernetes, Git and rendering calls block: off the event loop.
        return run_in_threadpool(method, *args, **kwargs)

    async def me(_: Request, who) -> Any:
        return platform.whoami(who)

    async def offering(_: Request, __) -> Any:
        return await call(platform.list_offering)

    async def list_golden_paths(_: Request, __) -> Any:
        return platform.list_golden_paths()

    async def create_repository(request: Request, who) -> Any:
        data = await body(request)
        return await call(platform.create_repository, who, request.path_params["name"], data.get("parameters") or {})

    async def propose_capability(request: Request, who) -> Any:
        data = await body(request)
        definition = data.get("definition")
        if not isinstance(definition, dict):
            raise golden_paths.InvalidRequest("definition must be a CapabilityDefinition object.")
        return await call(platform.propose_capability, who, definition, data.get("requesterName"))

    async def list_environments(request: Request, who) -> Any:
        return await call(platform.list_environments, who, request.query_params.get("team") or None)

    async def request_environment(request: Request, who) -> Any:
        data = await body(request)
        return await call(platform.request_environment, who, str(data.get("team") or ""), str(data.get("name") or ""),
                          str(data.get("purpose") or ""), str(data.get("size") or "small"), data.get("ttlHours", 8))

    async def get_environment(request: Request, who) -> Any:
        return await call(platform.get_environment, who, request.path_params["name"])

    async def delete_environment(request: Request, who) -> Any:
        return await call(platform.delete_environment, who, request.path_params["name"])

    async def deploy_service(request: Request, who) -> Any:
        data = await body(request)
        return await call(platform.deploy_service, who, request.path_params["name"], str(data.get("name") or ""),
                          data.get("image") or None, data.get("replicas", 1))

    async def service_status(request: Request, who) -> Any:
        return await call(platform.service_status, who, request.path_params["name"],
                          request.path_params["environment"], request.query_params.get("kind") or "SpringService")

    async def quality_status(request: Request, who) -> Any:
        return await call(platform.quality_status, who, request.path_params["name"])

    async def supply_chain_status(request: Request, who) -> Any:
        return await call(platform.supply_chain_status, who, request.path_params["name"])

    async def find_component(request: Request, who) -> Any:
        return await call(platform.find_component, who, request.query_params.get("name") or "",
                          request.query_params.get("version") or None)

    async def request_capability(request: Request, who) -> Any:
        data = await body(request)
        return await call(platform.request_capability, who, request.path_params["capability"],
                          str(data.get("name") or ""), data.get("environment") or None, data.get("parameters"))

    async def get_capability_request(request: Request, who) -> Any:
        return await call(platform.get_capability_request, who, request.path_params["capability"],
                          request.path_params["name"], request.query_params.get("environment") or None)

    async def get_approval(request: Request, who) -> Any:
        return await call(platform.get_approval, who, request.path_params["id"])

    async def list_approvals(request: Request, who) -> Any:
        return await call(platform.list_approvals, who, request.query_params.get("status") or None)

    async def decide_approval(request: Request, who) -> Any:
        data = await body(request)
        return await call(platform.decide_approval, who, request.path_params["id"], str(data.get("decision") or ""),
                          str(data.get("note") or ""))

    async def overview(_: Request, who) -> Any:
        return await call(platform.overview, who)

    async def list_agents(_: Request, __) -> Any:
        return platform.list_agents()

    async def run_agent(request: Request, who) -> Any:
        data = await body(request)
        return await call(platform.run_agent, who, request.path_params["name"], data.get("parameters") or {})

    async def list_agent_tasks(request: Request, who) -> Any:
        return await call(platform.list_agent_tasks, who, request.query_params.get("agent") or None)

    async def get_agent_task(request: Request, who) -> Any:
        return await call(platform.get_agent_task, who, request.path_params["task"])

    async def follow_agent_task(request: Request, _) -> Any:
        return await call(platform.follow_agent_task, request.path_params["task"],
                          request.headers.get("x-follow-token", ""))

    def name_of(request: Request) -> str:
        name = request.query_params.get("name") or ""
        if not name:
            raise golden_paths.InvalidRequest("Say which piece: name=<component, feature or resource>.")
        return name

    async def relation_graph(request: Request, who) -> Any:
        return await call(platform.relation_graph, who, request.query_params.get("sync") == "true")

    async def impact(request: Request, who) -> Any:
        return await call(platform.impact, who, name_of(request))

    async def needs(request: Request, who) -> Any:
        return await call(platform.needs, who, name_of(request))

    async def diagnosis(request: Request, who) -> Any:
        return await call(platform.diagnose, who, name_of(request), request.query_params.get("environment") or None)

    async def search_graph(request: Request, who) -> Any:
        return await call(platform.search_graph, who, request.query_params.get("q") or "")

    async def piece(request: Request, who) -> Any:
        return await call(platform.describe_piece, who, request.path_params["name"])

    async def converse(request: Request):
        """The assistant answers as it works: one JSON object per line."""
        try:
            identity = authenticator.identify(request.headers)
        except Unauthenticated as missing:
            return JSONResponse({"error": str(missing)}, status_code=401,
                                headers={"WWW-Authenticate": 'Bearer realm="platform"'})
        try:
            data = await body(request)
        except golden_paths.InvalidRequest as invalid:
            return JSONResponse({"error": str(invalid)}, status_code=422)
        if identity.kind != "person":
            return JSONResponse({"error": "The assistant is for people. Agents use the platform MCP server."},
                                status_code=403)

        def lines():
            for event in assistant.answer(identity, data.get("messages"), data.get("decisions")):
                yield json.dumps(event, default=str, ensure_ascii=False) + "\n"

        # A sync iterator: Starlette runs it in a thread (the model and the platform's calls block).
        return StreamingResponse(lines(), media_type="application/x-ndjson",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    async def healthz(_: Request) -> PlainTextResponse:
        return PlainTextResponse("ok")

    return Starlette(routes=[
        Route("/v1/me", handle(me), methods=["GET"]),
        Route("/v1/offering", handle(offering), methods=["GET"]),
        Route("/v1/golden-paths", handle(list_golden_paths), methods=["GET"]),
        Route("/v1/golden-paths/{name}/repositories", handle(create_repository, 201), methods=["POST"]),
        Route("/v1/capability-proposals", handle(propose_capability, 201), methods=["POST"]),
        Route("/v1/environments", handle(list_environments), methods=["GET"]),
        Route("/v1/environments", handle(request_environment, 201), methods=["POST"]),
        Route("/v1/environments/{name}", handle(get_environment), methods=["GET"]),
        Route("/v1/environments/{name}", handle(delete_environment), methods=["DELETE"]),
        Route("/v1/environments/{name}/services", handle(deploy_service, 201), methods=["POST"]),
        Route("/v1/environments/{environment}/services/{name}/status", handle(service_status), methods=["GET"]),
        Route("/v1/services/{name}/quality", handle(quality_status), methods=["GET"]),
        Route("/v1/services/{name}/supply-chain", handle(supply_chain_status), methods=["GET"]),
        Route("/v1/components", handle(find_component), methods=["GET"]),
        Route("/v1/capabilities/{capability}/requests", handle(request_capability, 201), methods=["POST"]),
        Route("/v1/capabilities/{capability}/requests/{name}", handle(get_capability_request), methods=["GET"]),
        Route("/v1/approvals", handle(list_approvals), methods=["GET"]),
        Route("/v1/approvals/{id}", handle(get_approval), methods=["GET"]),
        Route("/v1/approvals/{id}/decision", handle(decide_approval), methods=["POST"]),
        Route("/v1/overview", handle(overview), methods=["GET"]),
        Route("/v1/agents", handle(list_agents), methods=["GET"]),
        Route("/v1/agents/{name}/tasks", handle(run_agent, 201), methods=["POST"]),
        Route("/v1/agent-tasks", handle(list_agent_tasks), methods=["GET"]),
        Route("/v1/agent-tasks/{task}", handle(get_agent_task), methods=["GET"]),
        Route("/v1/agent-tasks/{task}/follow", handle(follow_agent_task, public=True), methods=["GET"]),
        Route("/v1/relation-graph", handle(relation_graph), methods=["GET"]),
        Route("/v1/relation-graph/impact", handle(impact), methods=["GET"]),
        Route("/v1/relation-graph/needs", handle(needs), methods=["GET"]),
        Route("/v1/relation-graph/diagnosis", handle(diagnosis), methods=["GET"]),
        Route("/v1/relation-graph/search", handle(search_graph), methods=["GET"]),
        Route("/v1/relation-graph/pieces/{name}", handle(piece), methods=["GET"]),
        Route("/v1/assistant", converse, methods=["POST"]),
        Route("/healthz", healthz),
    ])


def main() -> None:
    import uvicorn

    kube.load_kube_config()
    os.environ.setdefault("PLATFORM_COMPONENT", "platform-api")
    uvicorn.run(create_app(default_platform(), default_authenticator()),
                host="0.0.0.0", port=int(os.environ.get("PORT", "8083")))
