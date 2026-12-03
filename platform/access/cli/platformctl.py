#!/usr/bin/env python3
"""platformctl: the platform from the terminal, without a portal.

A thin channel of the platform API, like the portal and the platform MCP
server: the same Golden Paths, the same checks and the same identity,
whichever you use. You sign in once with the platform's identity provider
(Keycloak); the platform API knows who you are and which teams you are in.

    platformctl.py login                     # opens a sign-in page, once
    platformctl.py whoami
    platformctl.py environments
    platformctl.py request-environment checkout pr-123 "Test PR 123" --size small --ttl 8
    platformctl.py delete-environment pr-123
    platformctl.py golden-paths
    platformctl.py create spring-service name=loyalty-points description="Loyalty points" \\
        owner=checkout module=points environment=checkout-dev
    platformctl.py propose platform/capabilities/infrastructure/redis-cache/capability.yaml
    platformctl.py approvals                 # agents' requests of your teams waiting for a person
    platformctl.py approve load-test-1a2b --note "Load test of the week"   # approvers only
    platformctl.py reject load-test-1a2b --note "Use a medium one"
    platformctl.py agents                    # the platform's agents: API docs, version upgrade, PR review
    platformctl.py agent run version-upgrade repository=legacy-orders-service
    platformctl.py agent run pr-review repository=legacy-orders-service pullRequest=1
    platformctl.py agent status version-upgrade-1a2b3c4d
    platformctl.py supply-chain notifications-service      # SBOM and known vulnerabilities of main
    platformctl.py component commons-text                  # which services of your teams use it

For an agent with no OAuth sign-in of its own (Codex), a token for that
agent, on behalf of the person who signs in:

    platformctl.py login --client codex
    export PLATFORM_TOKEN="$(platformctl.py token --client codex)"

Settings (environment variables):
    PLATFORM_API_URL    default http://localhost:8083 (make up); on AWS, https://<host>:8083
    PLATFORM_ISSUER     default http://localhost:8180/realms/platform; on AWS, https://<host>:8180/realms/platform
    PLATFORM_TOKEN      an access token to use instead of the one from login (automation)
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

CLIENTS = ("platformctl", "codex")


def issuer() -> str:
    return os.environ.get("PLATFORM_ISSUER", "http://localhost:8180/realms/platform").rstrip("/")


def _token_file(client: str) -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "platformctl"
    return base / f"{client}.json"


def _post_form(url: str, data: dict[str, str]) -> dict[str, Any]:
    request = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(), method="POST")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as err:
        try:
            return json.loads(err.read()) | {"_status": err.code}
        except ValueError:
            raise SystemExit(f"The identity provider answered {err.code}.") from None
    except urllib.error.URLError as err:
        raise SystemExit(f"The identity provider is not reachable at {url}: {err.reason}") from None


def _save(client: str, tokens: dict[str, Any]) -> None:
    file = _token_file(client)
    file.parent.mkdir(parents=True, exist_ok=True)
    tokens["expires_at"] = time.time() + int(tokens.get("expires_in", 300))
    file.touch(mode=0o600, exist_ok=True)
    file.write_text(json.dumps(tokens))


def login(client: str) -> None:
    """OAuth device authorization grant: sign in in a browser, from any terminal."""
    endpoint = f"{issuer()}/protocol/openid-connect"
    # The realm requires PKCE (S256) on every person-facing client, including
    # the device flow (RFC 8628 with PKCE, as Keycloak implements it).
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    device = _post_form(f"{endpoint}/auth/device", {
        "client_id": client, "scope": "openid profile",
        "code_challenge": challenge, "code_challenge_method": "S256",
    })
    if "device_code" not in device:
        raise SystemExit(f"Could not start the sign-in: {device.get('error_description') or device}")
    print(f"Open {device.get('verification_uri_complete') or device['verification_uri']} and sign in"
          + ("" if device.get("verification_uri_complete") else f" with the code {device['user_code']}") + ".")
    interval = int(device.get("interval", 5))
    deadline = time.time() + int(device.get("expires_in", 600))
    while time.time() < deadline:
        time.sleep(interval)
        tokens = _post_form(f"{endpoint}/token", {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "device_code": device["device_code"], "client_id": client,
            "code_verifier": verifier,
        })
        error = tokens.get("error")
        if error == "authorization_pending":
            continue
        if error == "slow_down":
            interval += 5
            continue
        if error:
            raise SystemExit(f"Sign-in failed: {tokens.get('error_description') or error}")
        _save(client, tokens)
        print("Signed in.")
        return
    raise SystemExit("The sign-in expired. Run login again.")


def access_token(client: str = "platformctl") -> str:
    """The access token: PLATFORM_TOKEN, or the one from login, refreshed when it expires."""
    if token := os.environ.get("PLATFORM_TOKEN"):
        return token
    file = _token_file(client)
    if not file.exists():
        raise SystemExit(f"Not signed in: run platformctl.py login{'' if client == 'platformctl' else ' --client ' + client}.")
    tokens = json.loads(file.read_text())
    if tokens.get("expires_at", 0) - 30 > time.time():
        return tokens["access_token"]
    refreshed = _post_form(f"{issuer()}/protocol/openid-connect/token", {
        "grant_type": "refresh_token", "refresh_token": tokens.get("refresh_token", ""), "client_id": client,
    })
    if "access_token" not in refreshed:
        raise SystemExit("Your session expired: run platformctl.py login again.")
    _save(client, refreshed)
    return refreshed["access_token"]


def call(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    url = os.environ.get("PLATFORM_API_URL", "http://localhost:8083").rstrip("/") + path
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {access_token()}"}
    request = urllib.request.Request(url, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.loads(response.read() or b"null")
    except urllib.error.HTTPError as err:
        try:
            detail = json.loads(err.read())
        except ValueError:
            detail = {}
        raise SystemExit(f"The platform refused it ({err.code}): {detail.get('error', err.reason)}") from None
    except urllib.error.URLError as err:
        raise SystemExit(f"The platform API is not reachable at {url}: {err.reason}") from None


def load_definition(file: Path) -> dict[str, Any]:
    text = file.read_text()
    if file.suffix == ".json":
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        raise SystemExit("Reading YAML needs PyYAML (pip install pyyaml), or pass the definition as JSON.") from None
    return yaml.safe_load(text)


def show(result: Any) -> None:
    print(json.dumps(result, indent=2))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="platformctl", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("login", "Sign in with the platform's identity provider"),
                       ("logout", "Forget the tokens of login"),
                       ("token", "Print an access token (for agents without OAuth sign-in)")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--client", choices=CLIENTS, default="platformctl")
    commands.add_parser("whoami", help="Who the platform sees: you and your teams")
    environments = commands.add_parser("environments", help="List the environments of your teams")
    environments.add_argument("--team")
    request_env = commands.add_parser("request-environment", help="Request an ephemeral environment")
    request_env.add_argument("team")
    request_env.add_argument("name")
    request_env.add_argument("purpose")
    request_env.add_argument("--size", default="small", choices=("small", "medium", "large"))
    request_env.add_argument("--ttl", type=int, default=8, help="hours (max 72)")
    delete_env = commands.add_parser("delete-environment", help="Delete an environment of your teams")
    delete_env.add_argument("name")
    commands.add_parser("golden-paths", help="List the code Golden Paths and their parameters")
    create = commands.add_parser("create", help="Create a repository with a code Golden Path")
    create.add_argument("golden_path")
    create.add_argument("parameters", nargs="*", metavar="key=value")
    propose = commands.add_parser("propose", help="Propose a new platform capability (CapabilityDefinition)")
    propose.add_argument("definition", type=Path)
    propose.add_argument("--name", help="Your name, as it appears in the pull request")
    approvals = commands.add_parser("approvals", help="Agents' requests of your teams that wait for a person")
    approvals.add_argument("--all", action="store_true", help="Also the ones already decided")
    for name, text in (("approve", "Approve an agent's request (approver of its team, not for yourself)"),
                       ("reject", "Reject an agent's request (approver of its team, not for yourself)")):
        decide = commands.add_parser(name, help=text)
        decide.add_argument("id")
        decide.add_argument("--note", default="", help="Why, recorded with the decision")
    supply_chain = commands.add_parser("supply-chain", help="SBOM and known vulnerabilities of a service")
    supply_chain.add_argument("service")
    component = commands.add_parser("component", help="Which services of your teams use a library (from their SBOMs)")
    component.add_argument("name", help="name or group:name, for example commons-text")
    component.add_argument("--version")
    commands.add_parser("agents", help="List the platform agents (API docs, version upgrade, PR review...)")
    agent = commands.add_parser("agent", help="Run a platform agent or follow its tasks")
    agent_commands = agent.add_subparsers(dest="agent_command", required=True)
    agent_run = agent_commands.add_parser("run", help="Run an agent on a repository of your teams")
    agent_run.add_argument("name")
    agent_run.add_argument("parameters", nargs="*", metavar="key=value",
                           help="for example repository=legacy-orders-service")
    agent_status = agent_commands.add_parser("status", help="Status and result of a task")
    agent_status.add_argument("task")
    agent_commands.add_parser("tasks", help="Tasks on the repositories of your teams")
    args = parser.parse_args(argv)

    if args.command == "login":
        login(args.client)
    elif args.command == "logout":
        _token_file(args.client).unlink(missing_ok=True)
        print("Signed out.")
    elif args.command == "token":
        print(access_token(args.client))
    elif args.command == "whoami":
        show(call("GET", "/v1/me"))
    elif args.command == "environments":
        path = "/v1/environments" + (f"?team={urllib.parse.quote(args.team)}" if args.team else "")
        for env in call("GET", path):
            print(f"{env['name']:24} {env['team']:16} {env['size']:7} ready={env['ready']} "
                  f"requested-by={env.get('requested_by')} expires={env['expires_at']}")
    elif args.command == "request-environment":
        show(call("POST", "/v1/environments", {"team": args.team, "name": args.name, "purpose": args.purpose,
                                               "size": args.size, "ttlHours": args.ttl}))
    elif args.command == "delete-environment":
        show(call("DELETE", f"/v1/environments/{urllib.parse.quote(args.name)}"))
    elif args.command == "golden-paths":
        for path in call("GET", "/v1/golden-paths"):
            print(f"{path['name']}: {path['description']}")
            for p in path["parameters"]:
                flag = "required" if p.get("required") else f"default {p['default']}" if "default" in p else "optional"
                print(f"    {p['name']} ({flag}): {p.get('description', '')}")
    elif args.command == "create":
        bad = [p for p in args.parameters if "=" not in p]
        if bad:
            raise SystemExit(f"Parameters are key=value: {', '.join(bad)}")
        parameters = dict(p.split("=", 1) for p in args.parameters)
        show(call("POST", f"/v1/golden-paths/{args.golden_path}/repositories", {"parameters": parameters}))
    elif args.command == "supply-chain":
        result = call("GET", f"/v1/services/{urllib.parse.quote(args.service)}/supply-chain")
        if result.get("status") == "unknown":
            print(result.get("reason", "No supply chain evidence."))
            return
        counts = result.get("counts", {})
        print(f"{result['service']}: {result['status']} at {str(result.get('sourceCommit'))[:12]}. "
              f"{(result.get('sbom') or {}).get('components', '?')} components; "
              f"{counts.get('CRITICAL', 0)} critical, {counts.get('HIGH', 0)} high, {counts.get('MEDIUM', 0)} medium, "
              f"{counts.get('LOW', 0)} low; {result.get('fixable', 0)} with a fix.")
        print(f"SBOM: {(result.get('sbom') or {}).get('url', '-')}")
        for f in result.get("findings", []):
            if f["severity"] in ("CRITICAL", "HIGH"):
                print(f"  {f['severity']:8} {f['id']:20} {f['package']} {f['installed']} -> {f.get('fixed') or 'no fix'}"
                      f"{'  [blocks]' if f.get('blocking') else ''}")
    elif args.command == "component":
        query = urllib.parse.urlencode({"name": args.name, **({"version": args.version} if args.version else {})})
        result = call("GET", f"/v1/components?{query}")
        for s in result["services"]:
            vulnerabilities = ", ".join(s["vulnerabilities"]) or "no known vulnerabilities"
            print(f"{s['service']:28} {s['team']:14} {s['component']} {s['version']}  {vulnerabilities}")
        print(f"{len(result['services'])} of {result['searchedServices']} services of your teams use it."
              + (f" Without SBOM yet: {', '.join(result['withoutEvidence'])}." if result["withoutEvidence"] else ""))
    elif args.command == "agents":
        for a in call("GET", "/v1/agents"):
            print(f"{a['name']}: {a['title']} ({a['output']}). {a['description']}")
            for key, p in a["parameters"].items():
                flag = "required" if p.get("required") else "optional"
                print(f"    {key} ({flag}): {p.get('description', '')}")
    elif args.command == "agent" and args.agent_command == "run":
        bad = [p for p in args.parameters if "=" not in p]
        if bad:
            raise SystemExit(f"Parameters are key=value: {', '.join(bad)}")
        show(call("POST", f"/v1/agents/{urllib.parse.quote(args.name)}/tasks",
                  {"parameters": dict(p.split("=", 1) for p in args.parameters)}))
    elif args.command == "agent" and args.agent_command == "status":
        show(call("GET", f"/v1/agent-tasks/{urllib.parse.quote(args.task)}"))
    elif args.command == "agent" and args.agent_command == "tasks":
        for t in call("GET", "/v1/agent-tasks"):
            result = t.get("result") or {}
            link = (result.get("pullRequest") or result.get("review") or {}).get("url") or result.get("error", "")
            model = ", ".join((result.get("usage") or {}).get("models") or []) or result.get("model") or ""
            print(f"{t['task']:28} {t['status']:10} {t['repository']:26} {t['requestedBy']:24} {model:18} {link}")
    elif args.command == "approvals":
        listed = call("GET", "/v1/approvals" + ("" if args.all else "?status=pending"))
        if not listed:
            print("Nothing waiting for a person." if not args.all else "No approval requests.")
        for a in listed:
            request = a.get("request") or {}
            agent = a.get("agent") or "?"
            if a.get("on_behalf_of"):
                agent += f" for {a['on_behalf_of']}"
            what = f"{request.get('kind', 'Environment')} {request.get('name')} ({request.get('size', '-')})"
            decision = ("you can decide" if a.get("can_decide")
                        else f"you cannot decide: {a.get('cannot_decide_reason')}") if a["status"] == "pending" \
                else f"by {a.get('decided_by')}"
            print(f"{a['id']:28} {a['status']:9} {a.get('team') or '-':14} {agent:28} {what}  [{decision}]")
    elif args.command in ("approve", "reject"):
        show(call("POST", f"/v1/approvals/{urllib.parse.quote(args.id)}/decision",
                  {"decision": args.command, "note": args.note}))
    elif args.command == "propose":
        show(call("POST", "/v1/capability-proposals", {
            "definition": load_definition(args.definition),
            **({"requesterName": args.name} if args.name else {}),
        }))


if __name__ == "__main__":
    main(sys.argv[1:])
