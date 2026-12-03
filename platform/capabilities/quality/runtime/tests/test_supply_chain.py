import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
GATE = ROOT / "platform/capabilities/quality/supply-chain/gate.py"
SPEC = importlib.util.spec_from_file_location("supply_chain_gate", GATE)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)

SBOM = {"bomFormat": "CycloneDX", "specVersion": "1.6", "components": [
    {"group": "org.apache.commons", "name": "commons-text", "version": "1.9",
     "purl": "pkg:maven/org.apache.commons/commons-text@1.9?type=jar"},
    {"group": "com.google.guava", "name": "guava", "version": "31.1-jre",
     "purl": "pkg:maven/com.google.guava/guava@31.1-jre?type=jar"},
]}


def scan(*vulns):
    return {"SchemaVersion": 2, "Results": [{"Target": "bom.json", "Vulnerabilities": [
        {"VulnerabilityID": v[0], "PkgName": v[1], "InstalledVersion": v[2], "FixedVersion": v[3],
         "Severity": v[4], "Title": "t", "PrimaryURL": f"https://avd.aquasec.com/nvd/{v[0].lower()}"}
        for v in vulns]}]}


TEXT4SHELL = ("CVE-2022-42889", "org.apache.commons:commons-text", "1.9", "1.10.0", "CRITICAL")
GUAVA = ("CVE-2023-2976", "com.google.guava:guava", "31.1-jre", "32.0.0-android", "HIGH")
NO_FIX = ("CVE-2099-0001", "com.google.guava:guava", "31.1-jre", "", "CRITICAL")


def test_critical_with_a_fix_blocks_and_the_result_is_deterministic():
    first = gate.evaluate(SBOM, scan(GUAVA, TEXT4SHELL), gate.DEFAULT_POLICY, "abc")
    second = gate.evaluate(SBOM, scan(TEXT4SHELL, GUAVA, TEXT4SHELL), gate.DEFAULT_POLICY, "abc")
    assert first == second
    assert first["status"] == "failed"
    assert first["counts"]["CRITICAL"] == 1 and first["counts"]["HIGH"] == 1
    assert [f["id"] for f in first["findings"]] == ["CVE-2022-42889", "CVE-2023-2976"]
    assert first["findings"][0]["blocking"] and not first["findings"][1]["blocking"]
    assert first["sbom"]["components"] == 2
    assert first["components"][0]["purl"] == "pkg:maven/com.google.guava/guava@31.1-jre"


def test_without_a_fix_nothing_blocks_by_default():
    result = gate.evaluate(SBOM, scan(NO_FIX, GUAVA), gate.DEFAULT_POLICY, "abc")
    assert result["status"] == "passed"
    strict = gate.evaluate(SBOM, scan(NO_FIX), {"blockSeverities": ["CRITICAL"], "onlyWithFix": False}, "abc")
    assert strict["status"] == "failed"


def test_pull_request_is_blocked_only_by_what_it_adds_and_says_what_it_fixes():
    main = gate.evaluate(SBOM, scan(TEXT4SHELL, GUAVA), gate.DEFAULT_POLICY, "main1")
    fixed = gate.evaluate(SBOM, scan(GUAVA), gate.DEFAULT_POLICY, "pr1", baseline=main)
    assert fixed["status"] == "passed"
    assert fixed["comparedTo"] == {"sourceCommit": "main1", "fixed": ["CVE-2022-42889"], "new": [],
                                   "newBlocking": []}
    untouched = gate.evaluate(SBOM, scan(TEXT4SHELL), gate.DEFAULT_POLICY, "pr2", baseline=main)
    assert untouched["status"] == "passed"
    worse = gate.evaluate(SBOM, scan(GUAVA), gate.DEFAULT_POLICY, "pr3", baseline=fixed)
    assert worse["status"] == "passed"
    added = gate.evaluate(SBOM, scan(GUAVA, TEXT4SHELL), gate.DEFAULT_POLICY, "pr4", baseline=fixed)
    assert added["status"] == "failed" and added["comparedTo"]["newBlocking"] == ["CVE-2022-42889"]


def test_command_writes_evidence_and_summary(tmp_path, capsys):
    (tmp_path / "bom.json").write_text(json.dumps(SBOM))
    (tmp_path / "scan.json").write_text(json.dumps(scan(TEXT4SHELL)))
    code = gate.main(["--sbom", str(tmp_path / "bom.json"), "--scan", str(tmp_path / "scan.json"),
                      "--commit", "abc", "--root", str(tmp_path)])
    assert code == 1
    result = json.loads((tmp_path / ".platform/supply-chain/results.json").read_text())
    assert result["sourceCommit"] == "abc" and result["status"] == "failed"
    assert "| CRITICAL | CVE-2022-42889 | org.apache.commons:commons-text | 1.9 | 1.10.0 | yes |" in capsys.readouterr().out


def test_repositories_carry_the_same_gate():
    copies = [*ROOT.glob("examples/repositories/*/.platform/supply-chain/gate.py"),
              *ROOT.glob("platform/capabilities/golden-paths/*/skeleton/.platform/supply-chain/gate.py")]
    assert copies
    for copy in copies:
        assert copy.read_text() == GATE.read_text(), f"{copy} differs from {GATE}"
