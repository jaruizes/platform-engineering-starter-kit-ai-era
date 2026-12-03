#!/usr/bin/env python3
"""Supply chain gate of the platform pipeline: what a service is made of and
which known vulnerabilities it carries, as evidence linked to a commit.

    python3 .platform/supply-chain/gate.py --sbom target/bom.json --scan target/vulnerabilities.json \
        [--baseline baseline.json] [--commit SHA]

Inputs: the CycloneDX SBOM of the build (cyclonedx-maven-plugin) and the
Trivy scan of that SBOM (trivy sbom --format json). Output:
.platform/supply-chain/results.json, a summary on stdout (and in the job
summary when the runner offers one) and the exit code.

Policy (.platform/supply-chain/policy.json): findings of the blocking
severities (CRITICAL by default) that have a fixed version block. With a
baseline (the evidence of the default branch), a pull request is only blocked
by blocking findings it adds, and the result says which ones it fixed.

Deterministic: same inputs, same results.json. This file is a copy of
platform/capabilities/quality/supply-chain/gate.py; the platform keeps them equal.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")
DEFAULT_POLICY = {"blockSeverities": ["CRITICAL"], "onlyWithFix": True}


def _commit(root: Path) -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True,
                              check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def components(sbom: dict) -> list[dict]:
    """Libraries of the SBOM: group, name, version and package URL, sorted."""
    found = {}
    for component in sbom.get("components") or []:
        purl = component.get("purl") or ""
        key = purl.split("?")[0] or f"{component.get('group', '')}:{component.get('name', '')}@{component.get('version', '')}"
        found[key] = {"group": component.get("group", ""), "name": component.get("name", ""),
                      "version": component.get("version", ""), "purl": purl.split("?")[0]}
    return sorted(found.values(), key=lambda c: (c["group"], c["name"], c["version"]))


def findings(scan: dict, policy: dict) -> list[dict]:
    """Vulnerabilities of the Trivy report, one per (id, package), most severe first."""
    blocking = set(policy.get("blockSeverities") or [])
    only_with_fix = bool(policy.get("onlyWithFix", True))
    found = {}
    for result in scan.get("Results") or []:
        for vuln in result.get("Vulnerabilities") or []:
            severity = (vuln.get("Severity") or "UNKNOWN").upper()
            severity = severity if severity in SEVERITIES else "UNKNOWN"
            package = vuln.get("PkgName") or (vuln.get("PkgIdentifier") or {}).get("PURL", "")
            fixed = vuln.get("FixedVersion") or ""
            item = {
                "id": vuln.get("VulnerabilityID", ""),
                "package": package,
                "installed": vuln.get("InstalledVersion", ""),
                "fixed": fixed,
                "severity": severity,
                "title": (vuln.get("Title") or "")[:200],
                "url": vuln.get("PrimaryURL") or "",
                "blocking": severity in blocking and (bool(fixed) or not only_with_fix),
            }
            found[(item["id"], package, item["installed"])] = item
    return sorted(found.values(), key=lambda f: (SEVERITIES.index(f["severity"]), f["package"], f["id"]))


def _key(finding: dict) -> tuple[str, str]:
    return finding["id"], finding["package"]


def evaluate(sbom: dict, scan: dict, policy: dict, commit: str | None, baseline: dict | None = None) -> dict:
    items = findings(scan, policy)
    libraries = components(sbom)
    counts = {s: sum(1 for f in items if f["severity"] == s) for s in SEVERITIES}
    blocking = [f for f in items if f["blocking"]]
    result = {
        "schemaVersion": 1,
        "sourceCommit": commit,
        "sbom": {"format": "CycloneDX", "specVersion": sbom.get("specVersion"), "components": len(libraries),
                 "file": "sbom.cdx.json"},
        "policy": {"blockSeverities": list(policy.get("blockSeverities") or []),
                   "onlyWithFix": bool(policy.get("onlyWithFix", True))},
        "counts": counts,
        "fixable": sum(1 for f in items if f["fixed"]),
        "findings": items,
        "components": libraries,
    }
    if baseline is not None:
        before = {_key(f) for f in baseline.get("findings") or []}
        now = {_key(f) for f in items}
        new_blocking = [f for f in blocking if _key(f) not in before]
        result["comparedTo"] = {
            "sourceCommit": baseline.get("sourceCommit"),
            "fixed": sorted({f["id"] for f in baseline.get("findings") or [] if _key(f) not in now}),
            "new": sorted({f["id"] for f in items if _key(f) not in before}),
            "newBlocking": sorted({f["id"] for f in new_blocking}),
        }
        result["status"] = "failed" if new_blocking else "passed"
    else:
        result["status"] = "failed" if blocking else "passed"
    return result


def summary(result: dict) -> str:
    counts = result["counts"]
    lines = [
        f"## Supply chain: {result['status']}",
        "",
        f"SBOM (CycloneDX {result['sbom']['specVersion']}): {result['sbom']['components']} components. "
        f"Vulnerabilities: {counts['CRITICAL']} critical, {counts['HIGH']} high, {counts['MEDIUM']} medium, "
        f"{counts['LOW']} low; {result['fixable']} with a fixed version.",
        f"Blocking: {', '.join(result['policy']['blockSeverities']) or 'nothing'}"
        + (" with a fix available." if result["policy"]["onlyWithFix"] else "."),
    ]
    compared = result.get("comparedTo")
    if compared:
        lines += ["", f"Against {str(compared.get('sourceCommit') or 'the default branch')[:12]}: "
                      f"fixes {len(compared['fixed'])}, adds {len(compared['new'])} "
                      f"({len(compared['newBlocking'])} blocking)."]
        if compared["fixed"]:
            lines.append("Fixed: " + ", ".join(compared["fixed"][:30]))
        if compared["newBlocking"]:
            lines.append("New and blocking: " + ", ".join(compared["newBlocking"]))
    shown = [f for f in result["findings"] if f["severity"] in ("CRITICAL", "HIGH")][:25]
    if shown:
        lines += ["", "| Severity | Vulnerability | Package | Installed | Fixed in | Blocks |",
                  "|---|---|---|---|---|---|"]
        lines += [f"| {f['severity']} | {f['id']} | {f['package']} | {f['installed']} | {f['fixed'] or '-'} | "
                  f"{'yes' if f['blocking'] else 'no'} |" for f in shown]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--sbom", required=True, type=Path)
    parser.add_argument("--scan", required=True, type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--commit")
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(argv)

    root = args.root
    policy_file = root / ".platform/supply-chain/policy.json"
    policy = {**DEFAULT_POLICY, **(json.loads(policy_file.read_text()) if policy_file.exists() else {})}
    baseline = None
    if args.baseline and args.baseline.exists() and args.baseline.stat().st_size:
        baseline = json.loads(args.baseline.read_text())
    result = evaluate(json.loads(args.sbom.read_text()), json.loads(args.scan.read_text()), policy,
                      args.commit or os.environ.get("GITHUB_SHA") or _commit(root), baseline)
    out = root / ".platform/supply-chain/results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    text = summary(result)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as step_summary:
            step_summary.write(text)
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
