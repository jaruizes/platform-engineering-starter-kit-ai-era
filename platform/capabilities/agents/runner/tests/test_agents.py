import json
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from platform_agents import loop, run
from platform_agents.definition import catalog
from platform_agents.loop import AgentFailed
from platform_agents.workspace import Refused, Workspace

AGENTS = catalog()


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    (root / "src/main/java/demo").mkdir(parents=True)
    (root / "src/main/java/demo/App.java").write_text("package demo;\nimport javax.persistence.Entity;\nclass App {}\n")
    (root / "pom.xml").write_text("<project><version>2.7.18</version></project>\n")
    (root / ".gitea/workflows").mkdir(parents=True)
    (root / ".gitea/workflows/ci.yaml").write_text("on: push\n")
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"], cwd=root, check=True)
    return root


# --- Definitions -------------------------------------------------------------------------------

def test_the_agents_are_defined_with_their_guardrails():
    assert set(AGENTS) == {"api-docs", "capability-proposer", "pr-review", "service-docs", "version-upgrade", "vulnerability-fix"}
    assert AGENTS["pr-review"].output == "review" and not AGENTS["pr-review"].write
    assert AGENTS["version-upgrade"].output == "pull-request" and AGENTS["version-upgrade"].write
    assert "src/main/**" in AGENTS["api-docs"].protected_paths
    assert AGENTS["vulnerability-fix"].context == ("supply-chain",)
    for definition in AGENTS.values():
        if definition.write:
            assert ".platform/**" in definition.protected_paths, definition.name
    for definition in AGENTS.values():
        key = "repositories" if definition.target == "platform" else "repository"
        assert definition.parameters[key]["required"]
        assert definition.guardrails and definition.instructions.strip()


def test_task_values_take_the_defaults():
    values = AGENTS["version-upgrade"].values({"repository": "legacy-orders-service"})
    assert values["repository"] == "legacy-orders-service"
    assert "Java 21" in values["target"]


# --- Workspace ---------------------------------------------------------------------------------

def test_the_workspace_reads_and_searches_inside_the_repository(repo):
    ws = Workspace(repo)
    assert "pom.xml" in ws.list_files(".") and ".git/" not in ws.list_files(".")
    assert "1 package demo;" in ws.read_file("src/main/java/demo/App.java")
    assert "src/main/java/demo/App.java:2:" in ws.search(r"javax\.persistence", ".")
    for outside in ("../secrets", "/etc/passwd/../../x", ".git/config"):
        with pytest.raises(Refused):
            ws.read_file(outside)


def test_read_only_agents_cannot_write(repo):
    with pytest.raises(Refused, match="does not change"):
        Workspace(repo).write_file("README.md", "x")


def test_protected_paths_and_the_limit_of_changed_files(repo):
    ws = Workspace(repo, write_allowed=True, protected=("src/main/**", ".gitea/**", "pom.xml"), max_changed_files=2)
    for protected in ("src/main/java/demo/App.java", ".gitea/workflows/ci.yaml", "pom.xml"):
        with pytest.raises(Refused, match="protected"):
            ws.write_file(protected, "x")
    ws.write_file("docs/api/openapi.yaml", "openapi: 3.1.0\n")
    ws.write_file("docs/index.md", "# Docs\n")
    ws.write_file("docs/index.md", "# Docs v2\n")      # the same file again is not a new one
    with pytest.raises(Refused, match="at most 2"):
        ws.write_file("mkdocs.yml", "site_name: x\n")
    assert ws.changed == {"docs/api/openapi.yaml", "docs/index.md"}


# --- The loop ----------------------------------------------------------------------------------

def block(kind, **fields):
    return SimpleNamespace(type=kind, **fields)


def response(*content, stop="tool_use"):
    return SimpleNamespace(content=list(content), stop_reason=stop, model="claude-opus-5-5",
                           usage=SimpleNamespace(input_tokens=1000, output_tokens=200, cache_read_input_tokens=500,
                                                 cache_creation_input_tokens=0))


class FakeClient:
    """Plays a scripted conversation and records every request."""

    def __init__(self, responses):
        self.responses, self.requests = list(responses), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **params):
        self.requests.append(params)
        return self.responses.pop(0)


def test_the_loop_runs_tools_until_the_agent_opens_the_pull_request(repo):
    client = FakeClient([
        response(block("text", text="Reading the build."),
                 block("tool_use", id="1", name="read_file", input={"path": "pom.xml", "start_line": 1})),
        response(block("tool_use", id="2", name="write_file",
                       input={"path": "pom.xml", "content": "<project><version>3.5.0</version></project>\n"}),
                 block("tool_use", id="3", name="write_file", input={"path": ".git/config", "content": "x"})),
        response(block("tool_use", id="4", name="open_pull_request",
                       input={"title": "Upgrade to Spring Boot 3.5", "summary": "| was | now |"}), stop="tool_use"),
    ])
    ws = Workspace(repo, write_allowed=True, max_changed_files=10)
    outcome = loop.run(client, AGENTS["version-upgrade"], ws, "system", "task", log=lambda _: None)
    assert (outcome.output, outcome.title, outcome.turns) == ("pull-request", "Upgrade to Spring Boot 3.5", 3)
    assert "3.5.0" in (repo / "pom.xml").read_text()
    second_results = client.requests[2]["messages"][4]["content"]  # the list keeps growing
    assert second_results[1]["is_error"] and ".git is not part" in second_results[1]["content"]
    first = client.requests[0]
    assert first["model"] == "claude-opus-5-5" and first["thinking"] == {"type": "adaptive"}
    assert first["fallbacks"] == "default" and first["cache_control"] == {"type": "ephemeral"}
    assert {t["name"] for t in first["tools"]} == {"list_files", "read_file", "search", "write_file", "delete_file",
                                                    "open_pull_request"}
    assert outcome.usage.describe()["inputTokens"] == 3000
    assert outcome.usage.describe()["models"] == ["claude-opus-5-5"]


def test_the_review_agent_has_no_write_tools_and_ends_with_a_review(repo):
    client = FakeClient([response(block("tool_use", id="1", name="submit_review", input={
        "summary": "Blocking: javax left.", "verdict": "request_changes",
        "comments": [{"path": "src/main/java/demo/App.java", "line": 2, "severity": "blocking", "body": "jakarta"}]}))])
    outcome = loop.run(client, AGENTS["pr-review"], Workspace(repo), "s", "t", log=lambda _: None)
    assert (outcome.output, outcome.verdict, len(outcome.comments)) == ("review", "request_changes", 1)
    assert {t["name"] for t in client.requests[0]["tools"]} == {"list_files", "read_file", "search", "submit_review"}


def test_the_loop_stops_on_a_refusal_and_when_the_agent_never_finishes(repo):
    with pytest.raises(AgentFailed, match="declined"):
        loop.run(FakeClient([response(block("text", text="no"), stop="refusal")]), AGENTS["api-docs"],
                 Workspace(repo), "s", "t", log=lambda _: None)
    idle = [response(block("text", text="thinking..."), stop="end_turn")] * 3
    with pytest.raises(AgentFailed, match="without calling open_pull_request"):
        loop.run(FakeClient(idle), AGENTS["api-docs"], Workspace(repo), "s", "t", log=lambda _: None)


# --- Delivery in the Git server ----------------------------------------------------------------

class FakeGit:
    def __init__(self):
        self.pushed, self.pulls, self.reviews = [], [], []

    def git(self, cwd, *args, author=None):
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout

    def push_branch(self, workdir, repository, branch, message, author):
        self.pushed.append((repository, branch, message, author))

    def open_pull_request(self, repository, branch, base, title, body):
        self.pulls.append((repository, branch, base, title, body))
        return {"number": 7, "url": f"http://localhost:3000/platform/{repository}/pulls/7"}

    def review(self, repository, number, body, event, comments):
        self.reviews.append((repository, number, body, event, comments))
        if comments and comments[0]["line"] > 100:
            from platform_agents.git_server import GitServerError
            raise GitServerError("line outside the diff")
        return {"id": 1, "url": "http://localhost:3000/x/pulls/1/files"}


def test_a_pull_request_on_its_own_branch_never_on_main(repo, monkeypatch):
    monkeypatch.setenv("AGENT_REQUESTED_BY", "claude-code for marta")
    (repo / "pom.xml").write_text("<project><version>3.5.0</version></project>\n")
    git = FakeGit()
    outcome = loop.Outcome("pull-request", title="Upgrade", summary="Summary", turns=4)
    result = run.deliver(git, AGENTS["version-upgrade"], {"repository": "legacy-orders-service"}, "legacy-orders-service", repo, "main",
                         "t1", outcome)
    assert result["pullRequest"]["number"] == 7 and result["branch"] == "agent/version-upgrade-t1"
    repository, branch, message, author = git.pushed[0]
    assert branch != "main" and "Requested-by: claude-code for marta" in message
    assert author == ("Component Version Upgrader", "version-upgrade@agents.starterkit.local")
    assert "requested by claude-code for marta" in git.pulls[0][4]
    assert "Model unknown" in git.pulls[0][4]


def test_no_pull_request_without_changes(repo):
    git = FakeGit()
    result = run.deliver(git, AGENTS["version-upgrade"], {"repository": "x"}, "x", repo, "main", "t1",
                         loop.Outcome("pull-request", title="Nothing"))
    assert result["output"] == "no-changes" and git.pushed == []


def test_reviews_comment_or_request_changes_and_fall_back_to_the_body(repo):
    git = FakeGit()
    outcome = loop.Outcome("review", summary="Two problems", verdict="request_changes",
                           comments=[{"path": "a.java", "line": 500, "severity": "blocking", "body": "Fix it"}])
    result = run.deliver(git, AGENTS["pr-review"], {"repository": "x", "pullRequest": 3}, "x", repo, "main", "t2",
                         outcome)
    assert result["verdict"] == "request_changes"
    assert git.reviews[0][3] == "REQUEST_CHANGES" and git.reviews[0][4][0]["body"].startswith("**blocking**")
    # The line was outside the diff: the comment goes in the body instead.
    assert git.reviews[1][4] == [] and "`a.java:500`" in git.reviews[1][2]


def test_without_model_access_the_task_fails_with_what_to_do(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setenv("AGENT_NAME", "version-upgrade")
    monkeypatch.setattr(run, "RESULT_FILE", str(tmp_path / "result"))
    with pytest.raises(SystemExit):
        run.main()
    result = json.loads(Path(tmp_path / "result").read_text())
    assert result["status"] == "failed" and "platform-agents-model" in result["error"]


# --- Supply chain evidence ---------------------------------------------------------------------

EVIDENCE = {"status": "failed", "sourceCommit": "abc123", "sbom": {"components": 48}, "counts": {"CRITICAL": 1, "HIGH": 1, "LOW": 1},
            "policy": {"blockSeverities": ["CRITICAL"], "onlyWithFix": True},
            "findings": [
                {"id": "CVE-2022-42889", "package": "org.apache.commons:commons-text", "installed": "1.9",
                 "fixed": "1.10.0", "severity": "CRITICAL", "blocking": True},
                {"id": "CVE-2023-2976", "package": "com.google.guava:guava", "installed": "31.1-jre",
                 "fixed": "32.0.0-android", "severity": "HIGH", "blocking": False},
                {"id": "CVE-2020-8908", "package": "com.google.guava:guava", "installed": "31.1-jre",
                 "fixed": "32.0.0-android", "severity": "LOW", "blocking": False}]}


class EvidenceGit:
    def __init__(self, text):
        self.text, self.asked = text, []

    def raw_file(self, repository, path, ref):
        self.asked.append((repository, path, ref))
        return self.text


def test_the_remediation_agent_gets_the_evidence_of_the_default_branch():
    agent = AGENTS["vulnerability-fix"]
    git = EvidenceGit(json.dumps(EVIDENCE))
    context = run.load_context(agent, git, "notifications-service", agent.values({"repository": "notifications-service"}))
    assert git.asked == [("notifications-service", ".platform/supply-chain/results.json", "platform-supply-chain-evidence")]
    assert "Commit: abc123" in context
    assert "| CVE-2022-42889 | CRITICAL | org.apache.commons:commons-text | 1.9 | 1.10.0 | yes |" in context
    assert "CVE-2023-2976" in context and "CVE-2020-8908" not in context  # minimum severity HIGH
    chosen = run.load_context(agent, git, "x", agent.values({"repository": "x",
                                                             "vulnerabilities": "cve-2020-8908, CVE-1999-1"}))
    assert "CVE-2020-8908" in chosen and "CVE-2022-42889" not in chosen and "CVE-1999-1" in chosen
    message = run.task_message(agent, {"repository": "x"}, None, None, context)
    assert "Supply chain evidence" in message


def test_without_evidence_the_remediation_fails_and_the_review_goes_on():
    with pytest.raises(AgentFailed, match="no supply chain evidence"):
        run.load_context(AGENTS["vulnerability-fix"], EvidenceGit(None), "x", {"repository": "x"})
    assert run.load_context(AGENTS["pr-review"], EvidenceGit(None), "x", {"repository": "x"}) == ""
    review = run.load_context(AGENTS["pr-review"], EvidenceGit(json.dumps(EVIDENCE)), "x", {"repository": "x"})
    assert "CVE-2020-8908" in review  # a review sees every finding


def test_the_remediation_agent_cannot_touch_the_gate_or_hide_findings(repo):
    agent = AGENTS["vulnerability-fix"]
    ws = Workspace(repo, True, agent.protected_paths, agent.max_changed_files)
    for path in (".platform/supply-chain/policy.json", ".trivyignore", "sub/.trivyignore", ".gitea/workflows/ci.yaml"):
        with pytest.raises(Refused):
            ws.write_file(path, "x")
    ws.write_file("pom.xml", "<project/>")


def test_service_docs_links_to_standards_that_exist_and_leaves_the_api_contracts():
    agent = AGENTS["service-docs"]
    assert "docs/api/**" in agent.protected_paths and "src/main/**" in agent.protected_paths
    standards = Path(__file__).resolve().parents[5] / "platform/cognitive/knowledge/standards/docs"
    links = re.findall(r"/docs/default/component/engineering-standards/([\w/-]+)/", agent.instructions)
    assert len(links) >= 8
    for page in links:
        assert (standards / f"{page}.md").is_file(), page


# --- New Capabilities Proposer: reads other repositories, proposes in the platform one -----------

CAPABILITIES = Path(__file__).resolve().parents[3]


def git_repo(root, files):
    root.mkdir(parents=True)
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"], cwd=root, check=True)
    return root


class LocalGit(FakeGit):
    def __init__(self, repositories):
        super().__init__()
        self.repositories = repositories

    def repository(self, name):
        return {"default_branch": "main"} if name in self.repositories else None

    def clone(self, name, target, ref=None):
        subprocess.run(["git", "clone", "-q", str(self.repositories[name]), str(target)], check=True)


def test_the_proposer_reads_the_repositories_and_only_writes_definitions_in_the_platform_one(tmp_path, monkeypatch):
    agent = AGENTS["capability-proposer"]
    assert agent.target == "platform" and agent.parameters["repositories"]["type"] == "repositories"
    schema = (CAPABILITIES / "schema/capability-definition.schema.json").read_text()
    postgres = (CAPABILITIES / "infrastructure/postgres-database/capability.yaml").read_text()
    platform = git_repo(tmp_path / "platform", {
        "platform/capabilities/schema/capability-definition.schema.json": schema,
        "platform/capabilities/infrastructure/postgres-database/capability.yaml": postgres})
    orders = git_repo(tmp_path / "orders", {"README.md": "Orders, with its own Redis cache\n"})
    payments = git_repo(tmp_path / "payments", {"README.md": "Payments, with its own Redis cache\n"})
    git = LocalGit({"platform-starter-kit": platform, "orders": orders, "payments": payments})
    monkeypatch.setenv("PLATFORM_REPOSITORY", "platform-starter-kit")

    def fake_loop(client, definition, workspace, system, task, **_):
        assert ".sources/orders/" in task and ".sources/payments/" in task
        assert "Redis" in workspace.read_file(".sources/payments/README.md")
        for forbidden in (".sources/orders/README.md", "platform/capabilities/golden-paths/x/template.yaml",
                          "platform/capabilities/infrastructure/postgres-database/composition.yaml"):
            with pytest.raises(Refused):
                workspace.write_file(forbidden, "x")
        workspace.write_file("platform/capabilities/infrastructure/redis-cache/capability.yaml",
                             postgres.replace("name: postgres-database", "name: redis-cache"))
        workspace.write_file("platform/capabilities/infrastructure/broken/capability.yaml", "kind: Nope\n")
        return loop.Outcome("pull-request", title="Proposed capabilities: redis-cache", summary="Two teams cache.")

    monkeypatch.setattr(run.loop, "run", fake_loop)
    result = run.run_task(agent, {"repositories": "orders,payments"}, "t9", git, None, "m", True, tmp_path / "work")
    assert result["output"] == "pull-request" and git.pulls[0][0] == "platform-starter-kit"
    body = git.pulls[0][4]
    assert "`platform/capabilities/infrastructure/redis-cache/capability.yaml`: valid" in body
    assert "`platform/capabilities/infrastructure/broken/capability.yaml`: **not valid**" in body
    status = subprocess.run(["git", "status", "--porcelain"], cwd=tmp_path / "work/repo", capture_output=True,
                            text=True).stdout
    assert ".sources" not in status and "redis-cache" in status
