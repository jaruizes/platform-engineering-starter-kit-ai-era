#!/usr/bin/env python3
"""platformctl: the platform from the terminal, without a portal.

A thin channel of the platform API, like the portal and the platform MCP
server: the same Golden Paths, the same checks and the same identity,
whichever you use. You sign in once with the platform's identity provider
(Keycloak); the platform API knows who you are and which teams you are in.

    platformctl.py login                     # opens a sign-in page, once
    platformctl.py whoami
    platformctl.py overview                  # how the platform is now, for your teams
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
    platformctl.py agent run api-docs repository=shipments-service --wait   # waits for the pull request
    platformctl.py agent status version-upgrade-1a2b3c4d
    platformctl.py supply-chain notifications-service      # SBOM and known vulnerabilities of main
    platformctl.py component commons-text                  # which services of your teams use it
    platformctl.py impact shop-inventory                   # what breaks if it fails, and who owns it
    platformctl.py needs Comprar                           # what a business feature or a service needs
    platformctl.py diagnose Comprar                        # what could be failing, with live state
    platformctl.py find "¿quién gestiona el stock?"        # pieces of the catalog by what they mean
    platformctl.py graph [--sync]                          # the relation graph: pieces, features, backend
    platformctl.py ask "¿qué entornos tengo y cuánto cuestan?"   # the platform assistant, in your words
    platformctl.py chat                                    # a conversation with it (/new, /exit)

For an agent with no OAuth sign-in of its own (Codex), a token for that
agent, on behalf of the person who signs in:

    platformctl.py login --client codex
    export PLATFORM_TOKEN="$(platformctl.py token --client codex)"

Output: colors on a terminal (NO_COLOR turns them off); --json prints the
platform's answer as it is, for scripts and agents:

    platformctl.py --json agent tasks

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
import re
import secrets
import sys
import threading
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
    print(f"\n  {paint('Sign in to the platform', 'bold')}")
    print(f"  Open {paint(device.get('verification_uri_complete') or device['verification_uri'], 'cyan')}"
          + ("" if device.get("verification_uri_complete") else f" with the code {paint(device['user_code'], 'bold')}"))
    print(paint("  Waiting for you in the browser...", "dim"))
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
        print(f"  {dot('ok')} Signed in.")
        if client == "platformctl":
            hint("platformctl whoami   ·   platformctl overview")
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


def stream(path: str, body: dict[str, Any]) -> Any:
    """POST that answers with JSON lines (the assistant): one event per line, as they come."""
    url = os.environ.get("PLATFORM_API_URL", "http://localhost:8083").rstrip("/") + path
    request = urllib.request.Request(url, method="POST", data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "Accept": "application/x-ndjson",
        "Authorization": f"Bearer {access_token()}"})
    try:
        response = urllib.request.urlopen(request, timeout=300)
    except urllib.error.HTTPError as err:
        try:
            detail = json.loads(err.read())
        except ValueError:
            detail = {}
        raise SystemExit(f"The platform refused it ({err.code}): {detail.get('error', err.reason)}") from None
    except urllib.error.URLError as err:
        raise SystemExit(f"The platform API is not reachable at {url}: {err.reason}") from None
    with response:
        for line in response:
            if line.strip():
                yield json.loads(line)


# --- Output -----------------------------------------------------------------------------
# Colors, status dots and tables, with the standard library only. Colors only on a
# terminal, never with NO_COLOR; PLATFORM_COLOR=always forces them. --json prints the
# API's answer as it is, for scripts and agents.

def _color_on() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("PLATFORM_COLOR") == "always" or os.environ.get("FORCE_COLOR"):
        return True
    return sys.stdout.isatty() and os.environ.get("TERM") != "dumb"


COLOR = _color_on()
_CODES = {"bold": "1", "dim": "2", "italic": "3", "red": "31", "green": "32", "yellow": "33", "blue": "34",
          "magenta": "35", "cyan": "36", "grey": "90", "chip": "38;5;252;48;5;237", "accent": "38;5;203"}
_ANSI = re.compile(r"\x1b\[[0-9;]*m")

GOOD = {"up", "ready", "succeeded", "accepted", "approved", "created", "deleted", "proposed", "passed", "true", "ok",
        "synced", "healthy", "running-ok"}
WAIT = {"degraded", "running", "pending", "pending_approval", "waiting", "provisioning", "unknown", "false"}
BAD = {"failed", "denied", "rejected", "error", "expired", "down"}


def paint(text: Any, *styles: str) -> str:
    text = str(text)
    if not COLOR or not styles:
        return text
    return "".join(f"\x1b[{_CODES[s]}m" for s in styles) + text + "\x1b[0m"


def width(text: str) -> int:
    return len(_ANSI.sub("", text))


def pad(text: str, size: int) -> str:
    return text + " " * max(0, size - width(text))


def state_color(state: Any) -> str:
    value = str(state).lower()
    return "green" if value in GOOD else "red" if value in BAD else "yellow" if value in WAIT else "grey"


def dot(state: Any) -> str:
    return paint("●", state_color(state))


def badge(state: Any) -> str:
    return f"{dot(state)} {paint(str(state).replace('_', ' '), state_color(state))}"


def chip(text: Any) -> str:
    return paint(f" {text} ", "chip") if COLOR else f"[{text}]"


def heading(text: str, note: str = "") -> None:
    print()
    print(paint("▍", "accent") + paint(text, "bold") + (f"  {paint(note, 'dim', 'italic')}" if note else ""))


def hint(text: str) -> None:
    print(paint(f"  ↳ {text}", "green"))


def note(text: str) -> None:
    print(paint(f"  {text}", "dim"))


def fields(rows: list[tuple[str, Any]]) -> None:
    rows = [(k, v) for k, v in rows if v not in (None, "", [], {})]
    size = max((len(k) for k, _ in rows), default=0)
    for key, value in rows:
        print(f"  {paint(key.ljust(size), 'grey')}  {value}")


def table(headers: list[str], rows: list[list[Any]]) -> None:
    if not rows:
        return
    cells = [[str(c) for c in row] for row in rows]
    sizes = [max(width(h), *(width(r[i]) for r in cells)) for i, h in enumerate(headers)]
    print("  " + "  ".join(paint(h.upper().ljust(sizes[i]), "grey") for i, h in enumerate(headers)))
    for row in cells:
        print("  " + "  ".join(pad(c, sizes[i]) for i, c in enumerate(row)).rstrip())


def result_card(result: Any) -> None:
    """Any answer of the platform: its status first, then what matters, then the next step."""
    if not isinstance(result, dict):
        print(json.dumps(result, indent=2))
        return
    status = result.get("status")
    if status:
        print(f"\n  {badge(status)}")
    message = result.get("reason") or result.get("message")
    rest = [(k, v) for k, v in result.items()
            if k not in ("status", "next_step", "reason", "message", "follow") and not isinstance(v, (dict, list))]
    fields([(re.sub(r"([A-Z])", r" \1", k).capitalize(), link(v)) for k, v in rest])
    for key, value in result.items():
        if isinstance(value, list) and value and all(not isinstance(x, (dict, list)) for x in value):
            fields([(re.sub(r"([A-Z])", r" \1", key).capitalize(), ", ".join(str(x) for x in value))])
    if message:
        note(str(message))
    if result.get("next_step"):
        hint(str(result["next_step"]))


def link(value: Any) -> str:
    text = str(value)
    return paint(text, "cyan") if text.startswith(("http://", "https://")) else text


def ago(timestamp: Any) -> str:
    """'3 min ago' from an ISO time, or the time as it is."""
    from datetime import datetime, timezone

    try:
        then = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
    except ValueError:
        return str(timestamp or "")
    seconds = int((datetime.now(timezone.utc) - then).total_seconds())
    for unit, size in (("d", 86400), ("h", 3600), ("min", 60)):
        if abs(seconds) >= size:
            return f"{seconds // size} {unit} ago" if seconds > 0 else f"in {-seconds // size} {unit}"
    return "just now"


def load_definition(file: Path) -> dict[str, Any]:
    text = file.read_text()
    if file.suffix == ".json":
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        raise SystemExit("Reading YAML needs PyYAML (pip install pyyaml), or pass the definition as JSON.") from None
    return yaml.safe_load(text)




def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="platformctl", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="Print the platform's answer as JSON (scripts, agents)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("login", "Sign in with the platform's identity provider"),
                       ("logout", "Forget the tokens of login"),
                       ("token", "Print an access token (for agents without OAuth sign-in)")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--client", choices=CLIENTS, default="platformctl")
    commands.add_parser("whoami", help="Who the platform sees: you and your teams")
    commands.add_parser("overview", aliases=["status"],
                        help="How the platform is now, for your teams: environments, services, approvals, activity")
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
    impact = commands.add_parser("impact", help="What breaks if a service, database or broker fails, and who owns it")
    impact.add_argument("name", help="for example shop-inventory, shop-kafka or shop-orders-db")
    needs = commands.add_parser("needs", help="What a business feature or a service needs")
    needs.add_argument("name", help="a feature (Comprar) or a component (shop-orders)")
    diagnose = commands.add_parser("diagnose", help="What could be failing when a feature or a service gives errors")
    diagnose.add_argument("name", help="a feature (Comprar) or a component (shop-orders)")
    diagnose.add_argument("--environment", help="where it runs (default: the one in the catalog)")
    find = commands.add_parser("find", help="Pieces of the catalog by what they mean (relation graph)")
    find.add_argument("text", nargs="+")
    graph = commands.add_parser("graph", help="The relation graph: what it holds and where (FalkorDB)")
    graph.add_argument("--sync", action="store_true", help="Rebuild it from the catalog now")
    ask = commands.add_parser("ask", help="Ask the platform assistant, in your words (it asks before changing anything)")
    ask.add_argument("question", nargs="+")
    ask.add_argument("--yes", action="store_true", help="Say yes to the changes it proposes without asking")
    commands.add_parser("chat", help="A conversation with the platform assistant (/new starts again, /exit ends)")
    commands.add_parser("agents", help="List the platform agents (API docs, version upgrade, PR review...)")
    agent = commands.add_parser("agent", help="Run a platform agent or follow its tasks")
    agent_commands = agent.add_subparsers(dest="agent_command", required=True)
    agent_run = agent_commands.add_parser("run", help="Run an agent on a repository of your teams")
    agent_run.add_argument("name")
    agent_run.add_argument("parameters", nargs="*", metavar="key=value",
                           help="for example repository=legacy-orders-service")
    agent_run.add_argument("--wait", action="store_true", help="Wait for the pull request or the review")
    agent_status = agent_commands.add_parser("status", help="Status and result of a task")
    agent_status.add_argument("task")
    agent_commands.add_parser("tasks", help="Tasks on the repositories of your teams")
    args = parser.parse_args(argv)
    run(args)


def run(args: argparse.Namespace) -> None:
    raw = args.json

    def answer(result: Any, render=result_card) -> None:
        print(json.dumps(result, indent=2)) if raw else render(result)

    if args.command == "login":
        login(args.client)
    elif args.command == "logout":
        _token_file(args.client).unlink(missing_ok=True)
        print(f"{dot('ok')} Signed out.")
    elif args.command == "token":
        print(access_token(args.client))
    elif args.command == "whoami":
        answer(call("GET", "/v1/me"), show_identity)
    elif args.command in ("overview", "status"):
        answer(call("GET", "/v1/overview"), show_overview)
    elif args.command == "environments":
        path = "/v1/environments" + (f"?team={urllib.parse.quote(args.team)}" if args.team else "")
        answer(call("GET", path), show_environments)
    elif args.command == "request-environment":
        answer(call("POST", "/v1/environments", {"team": args.team, "name": args.name, "purpose": args.purpose,
                                                 "size": args.size, "ttlHours": args.ttl}))
    elif args.command == "delete-environment":
        answer(call("DELETE", f"/v1/environments/{urllib.parse.quote(args.name)}"))
    elif args.command == "golden-paths":
        answer(call("GET", "/v1/golden-paths"), show_golden_paths)
    elif args.command == "create":
        answer(call("POST", f"/v1/golden-paths/{args.golden_path}/repositories",
                    {"parameters": key_values(args.parameters)}))
    elif args.command == "supply-chain":
        answer(call("GET", f"/v1/services/{urllib.parse.quote(args.service)}/supply-chain"), show_supply_chain)
    elif args.command == "component":
        query = urllib.parse.urlencode({"name": args.name, **({"version": args.version} if args.version else {})})
        answer(call("GET", f"/v1/components?{query}"), show_component)
    elif args.command in ("impact", "needs", "diagnose"):
        query = {"name": args.name, **({"environment": args.environment} if getattr(args, "environment", None) else {})}
        path = {"impact": "impact", "needs": "needs", "diagnose": "diagnosis"}[args.command]
        answer(call("GET", f"/v1/relation-graph/{path}?{urllib.parse.urlencode(query)}"),
               {"impact": show_impact, "needs": show_needs, "diagnose": show_diagnosis}[args.command])
    elif args.command == "find":
        answer(call("GET", f"/v1/relation-graph/search?{urllib.parse.urlencode({'q': ' '.join(args.text)})}"),
               show_found)
    elif args.command == "graph":
        answer(call("GET", "/v1/relation-graph" + ("?sync=true" if args.sync else "")), show_graph)
    elif args.command == "agents":
        answer(call("GET", "/v1/agents"), show_agents)
    elif args.command == "agent" and args.agent_command == "run":
        started = call("POST", f"/v1/agents/{urllib.parse.quote(args.name)}/tasks",
                       {"parameters": key_values(args.parameters)})
        if not args.wait:
            answer(started)
        else:
            if not raw:
                result_card({k: v for k, v in started.items() if k != "next_step"})
            answer(wait_for_task(started["task"], quiet=raw), show_task)
    elif args.command == "agent" and args.agent_command == "status":
        answer(call("GET", f"/v1/agent-tasks/{urllib.parse.quote(args.task)}"), show_task)
    elif args.command == "agent" and args.agent_command == "tasks":
        answer(call("GET", "/v1/agent-tasks"), show_tasks)
    elif args.command == "approvals":
        answer(call("GET", "/v1/approvals" + ("" if args.all else "?status=pending")),
               lambda listed: show_approvals(listed, args.all))
    elif args.command in ("approve", "reject"):
        answer(call("POST", f"/v1/approvals/{urllib.parse.quote(args.id)}/decision",
                    {"decision": args.command, "note": args.note}))
    elif args.command == "ask":
        Conversation(raw=raw, always_yes=args.yes).ask(" ".join(args.question))
    elif args.command == "chat":
        Conversation(raw=raw).chat()
    elif args.command == "propose":
        answer(call("POST", "/v1/capability-proposals", {
            "definition": load_definition(args.definition),
            **({"requesterName": args.name} if args.name else {}),
        }))


def key_values(parameters: list[str]) -> dict[str, str]:
    bad = [p for p in parameters if "=" not in p]
    if bad:
        raise SystemExit(f"Parameters are key=value: {', '.join(bad)}")
    return dict(p.split("=", 1) for p in parameters)


def wait_for_task(task: str, quiet: bool = False) -> dict[str, Any]:
    """Polls the task until it succeeds or fails, with a line that says it is still working."""
    frames, started, current = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏", time.time(), {}
    while True:
        current = call("GET", f"/v1/agent-tasks/{urllib.parse.quote(task)}")
        if current.get("status") in ("succeeded", "failed"):
            break
        for i in range(10):
            if not quiet and sys.stdout.isatty():
                spent = int(time.time() - started)
                print(f"\r  {paint(frames[i % len(frames)], 'yellow')} {task} working "
                      f"{paint(f'{spent // 60}:{spent % 60:02d}', 'dim')}", end="", flush=True)
            time.sleep(1)
    if not quiet and sys.stdout.isatty():
        print("\r" + " " * 60 + "\r", end="")
    return current


# --- The platform assistant ----------------------------------------------------------------
# The model runs in the platform; this only sends the conversation and shows the answer
# as it comes: the operations it runs (dim), its words, and each change it proposes,
# which runs only after your yes.

class Spinner:
    """'thinking' while nothing arrives, on a terminal only."""

    def __init__(self, out: Any = None) -> None:
        self.out = out or sys.stdout
        self.active = self.out.isatty() if hasattr(self.out, "isatty") else False
        self._waiting = threading.Event()
        self._shown = False
        self._lock = threading.Lock()
        self._stop = threading.Event()
        if self.active:
            threading.Thread(target=self._spin, daemon=True).start()

    def _spin(self) -> None:
        frames, i = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏", 0
        while not self._stop.is_set():
            if self._waiting.wait(0.1) and not self._stop.wait(0.4):
                with self._lock:
                    if self._waiting.is_set():
                        self.out.write(f"\r  {paint(frames[i % len(frames)], 'yellow')} {paint('thinking', 'dim')}")
                        self.out.flush()
                        self._shown, i = True, i + 1

    def wait(self) -> None:
        self._waiting.set()

    def clear(self) -> None:
        with self._lock:
            self._waiting.clear()
            if self._shown:
                self.out.write("\r" + " " * 20 + "\r")
                self.out.flush()
                self._shown = False

    def close(self) -> None:
        self.clear()
        self._stop.set()


def _yes(question: str) -> bool:
    try:
        reply = input(question)
    except EOFError:
        return False
    return reply.strip().lower() in ("y", "yes", "s", "si", "sí")


class Conversation:
    def __init__(self, send=None, confirm=None, raw: bool = False, always_yes: bool = False) -> None:
        self.send = send or (lambda messages, decisions: stream(
            "/v1/assistant", {"messages": messages, **({"decisions": decisions} if decisions is not None else {})}))
        self.confirm = confirm or _yes
        self.raw, self.always_yes = raw, always_yes
        self.messages: list[dict[str, Any]] = []
        self._code = False          # inside `code` of the answer
        self._column = 0            # where the cursor is on its line

    def _write(self, text: str) -> None:
        sys.stdout.write(text)
        sys.stdout.flush()
        self._column = 0 if text.endswith("\n") else self._column + len(text)

    def _line(self, text: str) -> None:
        if self._column:
            self._write("\n")
        self._write(text + "\n")

    def _text(self, text: str) -> None:
        """The answer as it arrives, with `names` in color."""
        if not COLOR:
            self._write(text.replace("**", ""))
            return
        out = []
        for part in re.split(r"(`)", text):
            if part == "`":
                self._code = not self._code
                out.append("\x1b[36m" if self._code else "\x1b[0m")
            else:
                out.append(part.replace("**", ""))
        self._write("".join(out))

    def _tool(self, event: dict[str, Any]) -> None:
        arguments = " ".join(f"{k}={v}" for k, v in (event.get("input") or {}).items()
                             if v not in ("", None, {}) and not isinstance(v, (dict, list)))
        if event.get("declined"):
            self._line(f"  {paint('○', 'grey')} {paint(event['name'] + ' not done', 'dim')}")
        elif not event.get("ok"):
            self._line(f"  {dot('failed')} {paint(event['name'], 'dim')} {paint(event.get('error', ''), 'red')}")
        elif event.get("write"):
            result = event.get("result") if isinstance(event.get("result"), dict) else {}
            self._line(f"  {badge(result.get('status', 'ok'))} {paint(event['name'], 'bold')} {arguments}")
        else:
            self._line(paint(f"  · {event['name']} {arguments}".rstrip(), "dim"))

    def _decide(self, actions: list[dict[str, Any]]) -> dict[str, bool]:
        decisions = {}
        for action in actions:
            self._line("")
            self._line(f"  {paint('?', 'yellow', 'bold')} {paint(action.get('description') or action['name'], 'bold')}")
            if self.always_yes:
                decisions[action["id"]] = True
                self._line(paint("    yes (--yes)", "dim"))
            else:
                decisions[action["id"]] = self.confirm(f"    {paint('Do it? [y/N] ', 'yellow')}")
        return decisions

    def ask(self, question: str) -> bool:
        """One question, until its answer (with the changes it proposes decided). False if it failed."""
        messages, decisions = self.messages + [{"role": "user", "content": question}], None
        spinner = Spinner() if not self.raw else None
        try:
            while True:
                proposed = None
                if spinner:
                    spinner.wait()
                for event in self.send(messages, decisions):
                    if spinner:
                        spinner.clear()
                    if self.raw:
                        print(json.dumps({k: v for k, v in event.items() if k != "messages"}, ensure_ascii=False))
                    kind = event.get("type")
                    if kind == "text" and not self.raw:
                        self._text(event["text"])
                    elif kind == "tool" and not self.raw:
                        self._tool(event)
                    elif kind == "confirm":
                        proposed = event
                    elif kind == "error":
                        if not self.raw:
                            self._line(f"  {dot('failed')} {paint(event.get('error', 'error'), 'red')}")
                        return False
                    elif kind == "done":
                        self.messages = event.get("messages") or []
                        if not self.raw:
                            self._done(event.get("usage") or {})
                        return True
                    if spinner and kind in ("tool",):
                        spinner.wait()
                if proposed is None:
                    self._line(f"  {dot('failed')} {paint('The answer was cut: ask again.', 'red')}")
                    return False
                if self.raw:
                    # Scripts never say yes on their own: the changes are not done.
                    return True
                if spinner:
                    spinner.clear()
                messages, decisions = proposed["messages"], self._decide(proposed["actions"])
        finally:
            if spinner:
                spinner.close()
            if self._code and COLOR:
                self._write("\x1b[0m")
            self._code = False

    def _done(self, usage: dict[str, Any]) -> None:
        if self._column:
            self._write("\n")
        tokens = (usage.get("inputTokens", 0) + usage.get("outputTokens", 0) + usage.get("cacheReadTokens", 0)
                  + usage.get("cacheWriteTokens", 0))
        if tokens:
            models = ", ".join(usage.get("models") or [])
            note(f"{models + ' · ' if models else ''}{tokens / 1000:.1f}k tokens · ~${usage.get('estimatedCostUsd', 0)}")

    def chat(self) -> None:
        print(paint("▍", "accent") + paint("Platform assistant", "bold") + "  " +
              paint("ask in your words · it asks before changing anything · /new starts again · /exit", "dim"))
        while True:
            try:
                question = input(f"\n{paint('›', 'accent', 'bold')} ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return
            if question in ("/exit", "/quit", "exit", "quit"):
                return
            if question == "/new":
                self.messages = []
                note("New conversation.")
                continue
            if question:
                try:
                    self.ask(question)
                except KeyboardInterrupt:
                    self._line(paint("  (stopped)", "dim"))


# --- What each command shows ---------------------------------------------------------------

def show_identity(me: dict[str, Any]) -> None:
    who = me.get("person") or me.get("agent") or "?"
    heading(f"{who}", "who the platform sees")
    fields([("Kind", me.get("kind")),
            ("Acting as", f"{me['agent']} for {me['person']}" if me.get("agent") and me.get("person") else None),
            ("Teams", " ".join(chip(t) for t in me.get("teams") or []) or paint("no team", "yellow")),
            ("Roles", " ".join(chip(r) for r in me.get("roles") or [])),
            ("Channel", me.get("channel")),
            ("Agent chain", " → ".join(me.get("agentChain") or []))])


def show_overview(view: dict[str, Any]) -> None:
    identity = view.get("identity") or {}
    heading("Platform now", f"{identity.get('person') or identity.get('agent')} · {view.get('scope')}")
    metrics = view.get("metrics") or {}
    environments, services = view.get("environments") or [], view.get("services") or []
    approvals = [a for a in view.get("approvals") or [] if a.get("status") == "pending"]
    not_ready = [e for e in environments if not e.get("ready")] + [s for s in services if not s.get("ready")]
    tiles = [
        ("Environments", f"{len(environments)} active, {sum(1 for e in environments if e.get('ready'))} ready",
         "ok" if environments and not any(not e.get("ready") for e in environments) else "pending"),
        ("Services", f"{len(services)} deployed, {sum(1 for s in services if s.get('ready'))} ready",
         "ok" if not any(not s.get("ready") for s in services) else "pending"),
        ("Approvals", f"{len(approvals)} waiting for a person", "pending" if approvals else "ok"),
        ("Policy", f"{metrics.get('denied_by_policy', 0)} agent requests stopped by guardrails", "ok"),
        ("Cost", f"{metrics.get('daily_cost_eur', 0)} EUR/day, {metrics.get('agent_share', 0)}% asked by agents", "ok"),
    ]
    size = max(len(t[0]) for t in tiles)
    for label, text, state in tiles:
        print(f"  {dot(state)} {paint(label.ljust(size), 'bold')}  {text}")
    if environments:
        heading("Environments")
        show_environments(environments, header=False)
    if services:
        heading("Services")
        table(["", "service", "namespace", "replicas", "requested by"],
              [[dot("ready" if s.get("ready") else "pending"), paint(s["name"], "bold"), s.get("namespace", ""),
                s.get("replicas", ""), s.get("requested_by") or ""] for s in services])
    if approvals:
        heading("Waiting for a person")
        show_approvals(approvals, False, header=False)
    activity = view.get("activity") or []
    if activity:
        heading("Latest activity")
        for a in activity[:8]:
            state = "failed" if a.get("warning") or "Denied" in a.get("action", "") else "ok"
            print(f"  {dot(state)} {paint(ago(a.get('time')).rjust(11), 'dim')}  {a.get('message', '')}")
    if not_ready:
        hint("Something is not ready yet: platformctl environments, or the AI Platform page of the portal.")


def show_environments(environments: list[dict[str, Any]], header: bool = True) -> None:
    if header:
        heading("Environments", f"{len(environments)} of your teams")
    if not environments:
        note("No environments. Request one: platformctl request-environment <team> <name> \"<purpose>\"")
        return
    table(["", "environment", "team", "size", "requested by", "expires", "EUR/day"],
          [[dot("ready" if e.get("ready") else "pending"), paint(e["name"], "bold"), chip(e["team"]), e.get("size", ""),
            (e.get("requested_by") or "") + (f" for {e['on_behalf_of']}" if e.get("on_behalf_of") else ""),
            ago(e.get("expires_at")), e.get("estimated_daily_cost_eur", "")] for e in environments])


def show_golden_paths(paths: list[dict[str, Any]]) -> None:
    heading("Golden Paths", "what you can create from the terminal")
    for path in paths:
        print(f"\n  {paint(path['name'], 'bold')}  {paint(path.get('description', ''), 'dim')}")
        for p in path["parameters"]:
            flag = (paint("required", "accent") if p.get("required")
                    else paint(f"default {p['default']}", "grey") if "default" in p else paint("optional", "grey"))
            print(f"    {paint(p['name'], 'cyan'):<24} {flag}  {p.get('description', '')}")
    hint("platformctl create <golden-path> key=value ...")


def show_supply_chain(result: dict[str, Any]) -> None:
    if result.get("status") == "unknown":
        print(f"  {dot('unknown')} {result.get('reason', 'No supply chain evidence.')}")
        return
    counts, sbom = result.get("counts", {}), result.get("sbom") or {}
    heading(result["service"], f"supply chain of main at {str(result.get('sourceCommit'))[:12]}")
    print(f"  {badge(result['status'])}  {sbom.get('components', '?')} components, "
          f"{result.get('fixable', 0)} vulnerabilities with a fix")
    print("  " + "  ".join(paint(f"{counts.get(level, 0)} {level.lower()}", color)
                           for level, color in (("CRITICAL", "red"), ("HIGH", "accent"), ("MEDIUM", "yellow"),
                                                ("LOW", "grey"))))
    serious = [f for f in result.get("findings", []) if f["severity"] in ("CRITICAL", "HIGH")]
    if serious:
        print()
        table(["severity", "vulnerability", "package", "installed", "fixed in", ""],
              [[paint(f["severity"], "red" if f["severity"] == "CRITICAL" else "accent"), f["id"], f["package"],
                f["installed"], f.get("fixed") or paint("no fix", "grey"),
                paint("blocks", "red", "bold") if f.get("blocking") else ""] for f in serious])
    fields([("SBOM", link(sbom.get("url", "")))])
    if result.get("fixable"):
        hint(f"platformctl agent run vulnerability-fix repository={result['service']}")


def show_component(result: dict[str, Any]) -> None:
    heading("Who uses it", f"{len(result['services'])} of {result['searchedServices']} services of your teams")
    table(["", "service", "team", "component", "version", "known vulnerabilities"],
          [[dot("failed" if s["vulnerabilities"] else "ok"), paint(s["service"], "bold"), chip(s["team"]),
            s["component"], s["version"], ", ".join(s["vulnerabilities"]) or paint("none", "grey")]
           for s in result["services"]])
    if result["withoutEvidence"]:
        note(f"Without SBOM yet: {', '.join(result['withoutEvidence'])}")


# --- Relation graph -----------------------------------------------------------------------

SEVERITY_TEXT = {"down": "down", "degraded": "degraded", "buffered": "keeps working"}


def _label(piece: dict[str, Any]) -> str:
    return piece.get("title") or piece["name"]


def _chain(path: list[str]) -> str:
    return paint(" → ".join(path), "dim")


def severity(level: str) -> str:
    color = {"down": "red", "degraded": "yellow", "buffered": "cyan"}.get(level, "grey")
    return f"{paint('●', color)} {paint(SEVERITY_TEXT.get(level, level), color)}"


def show_impact(result: dict[str, Any]) -> None:
    target = result["target"]
    heading(f"If {_label(target)} fails", " · ".join(filter(None, [target.get("type"), target.get("owner")])))
    if result["features"]:
        print()
        for f in result["features"]:
            print(f"  {severity(f['severity'])}  {paint(_label(f), 'bold')}  {chip(f.get('owner', ''))}")
            print(f"     {paint(f['why'], 'dim')}")
    else:
        print(f"\n  {paint('No business feature goes down.', 'green')}")
    if result.get("unaffectedFeatures"):
        note(f"Keep working: {', '.join(result['unaffectedFeatures'])}")
    if result["components"]:
        heading("Affected pieces", "the chain explains why")
        table(["", "piece", "team", "chain"],
              [[severity(c["severity"]), paint(c["name"], "bold"), chip(c.get("owner", "")), _chain(c["path"])]
               for c in result["components"]])
    if result["teams"]:
        heading("Who to call")
        for t in result["teams"]:
            print(f"  {chip(t['team'])}  {', '.join(t['affected'])}")
    if target.get("runbook"):
        hint(f"Runbook: {target['runbook']}")


def show_needs(result: dict[str, Any]) -> None:
    target = result["target"]
    heading(f"What {_label(target)} needs", f"{len(result['needs'])} pieces")
    table(["if it fails", "piece", "type", "team", "chain"],
          [[severity(n["ifItFails"]), paint(n["name"], "bold"), n.get("type", ""), chip(n.get("owner", "")),
            _chain(n["path"])] for n in result["needs"]])


def show_diagnosis(result: dict[str, Any]) -> None:
    heading(f"Why {_label(result['target'])} could be failing", "the pieces it needs, with their live state")
    print(f"\n  {paint(result['conclusion'], 'bold')}\n")
    table(["state", "piece", "verdict", "team", "live"],
          [[badge(c["state"]), paint(c["name"], "bold"),
            paint(c["verdict"], "red" if c["verdict"] == "likely cause" else "grey"), chip(c.get("owner", "")),
            paint(c.get("detail", ""), "dim")] for c in result["candidates"]])
    causes = [c for c in result["candidates"] if c["verdict"] == "likely cause" and c.get("runbook")]
    for c in causes:
        hint(f"Runbook of {c['name']}: {c['runbook']}")


def show_found(result: dict[str, Any]) -> None:
    heading(f"“{result['query']}”", result.get("method", ""))
    for r in result["results"]:
        print(f"\n  {paint(_label(r), 'bold')}  {paint(r['kind'], 'grey')}  {chip(r.get('owner', ''))}")
        if r.get("description"):
            print(f"    {paint(r['description'], 'dim')}")
        if r.get("features"):
            print(f"    {paint('serves', 'grey')} {', '.join(r['features'])}")


def show_graph(result: dict[str, Any]) -> None:
    heading("Relation graph", f"{result['backend']} · {result.get('semanticSearch', '')}")
    fields([("Synced", ago(result.get("syncedAt"))), ("Relations", result.get("relations")),
            ("Pieces", ", ".join(f"{v} {k}" for k, v in sorted(result.get("nodes", {}).items())))])
    if result.get("note"):
        note(result["note"])
    if result.get("features"):
        heading("Business features")
        for f in result["features"]:
            print(f"  {paint(f.get('title') or f['name'], 'bold')}  {paint(f.get('description', ''), 'dim')}")
    hint("platformctl impact <piece> · platformctl diagnose <feature>")


def show_agents(agents: list[dict[str, Any]]) -> None:
    heading("Platform agents", "work the platform does for your teams; a person decides on the result")
    for a in agents:
        output = "pull request" if a["output"] == "pull-request" else a["output"]
        where = " in the platform repository" if a.get("target") == "platform" else ""
        print(f"\n  {paint(a['title'], 'bold')}  {chip(a['name'])}  {paint('→ ' + output + where, 'green')}")
        print(f"    {paint(a['description'], 'dim')}")
        for key, p in a["parameters"].items():
            flag = paint("required", "accent") if p.get("required") else paint("optional", "grey")
            print(f"    {paint(key, 'cyan')} {flag}  {p.get('description', '')}")
    hint("platformctl agent run <agent> key=value ... --wait")


def show_task(task: dict[str, Any]) -> None:
    result = task.get("result") or {}
    usage = result.get("usage") or {}
    heading(task["task"], f"{task.get('agent')} on {task.get('repository')}")
    print(f"  {badge(task['status'])}")
    url = (result.get("pullRequest") or result.get("review") or {}).get("url")
    fields([("Requested by", task.get("requestedBy")), ("On behalf of", task.get("onBehalfOf")),
            ("Started", ago(task.get("startedAt"))),
            ("Result", link(url) if url else "nothing to change" if result.get("output") == "no-changes" else None),
            ("Verdict", result.get("verdict")),
            ("Model", ", ".join(usage.get("models") or []) or result.get("model")),
            ("Cost", f"about {usage['estimatedCostUsd']} USD, {result.get('turns', '?')} turns"
             if usage.get("estimatedCostUsd") is not None else None)])
    if result.get("error"):
        print(f"  {paint(result['error'], 'red')}")
    if result.get("summary"):
        print()
        for line in result["summary"].splitlines()[:25]:
            print(f"  {paint('│', 'grey')} {line}")
    if task["status"] == "running":
        hint(f"platformctl agent status {task['task']}   (or agent run ... --wait)")


def show_tasks(tasks: list[dict[str, Any]]) -> None:
    heading("Agent tasks", "on the repositories of your teams")
    if not tasks:
        note("No tasks yet: platformctl agents")
        return
    rows = []
    for t in tasks:
        result = t.get("result") or {}
        url = (result.get("pullRequest") or result.get("review") or {}).get("url")
        rows.append([dot(t["status"]), paint(t["task"], "bold"), t["repository"], t["requestedBy"].split("/")[-1],
                     ago(t.get("startedAt")), link(url) if url else paint(result.get("error", "")[:60], "red")])
    table(["", "task", "repository", "by", "started", "result"], rows)


def show_approvals(listed: list[dict[str, Any]], everything: bool, header: bool = True) -> None:
    if header:
        heading("Approvals", "agents' requests of your teams" if everything else "waiting for a person")
    if not listed:
        note("Nothing waiting for a person." if not everything else "No approval requests.")
        return
    rows = []
    for a in listed:
        request = a.get("request") or {}
        agent = (a.get("agent") or "?") + (f" for {a['on_behalf_of']}" if a.get("on_behalf_of") else "")
        if a["status"] == "pending":
            decision = paint("you can decide", "green") if a.get("can_decide") else paint(
                f"not you: {a.get('cannot_decide_reason')}", "grey")
        else:
            decision = f"by {a.get('decided_by')}"
        rows.append([dot(a["status"]), paint(a["id"], "bold"), chip(a.get("team") or "-"), agent,
                     f"{request.get('kind', 'Environment')} {request.get('name')} ({request.get('size', '-')})",
                     decision])
    table(["", "request", "team", "asked by", "what", "decision"], rows)
    if any(a.get("can_decide") for a in listed):
        hint('platformctl approve <request> --note "why"   ·   platformctl reject <request> --note "why"')

if __name__ == "__main__":
    main(sys.argv[1:])
