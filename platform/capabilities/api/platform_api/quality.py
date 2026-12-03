"""Read-only access to commit-linked quality evidence in service repositories."""
from __future__ import annotations

import json
import os
import re
import base64
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SERVICE = re.compile(r"^[a-z0-9]([-a-z0-9]{0,38}[a-z0-9])?$")


def _sonar_snapshot(service: str) -> dict | None:
    base = os.getenv("SONAR_HOST_URL", "").rstrip("/")
    token = os.getenv("SONAR_TOKEN", "")
    if not base or not token:
        return None
    auth = base64.b64encode(f"{token}:".encode()).decode()

    def get(path: str) -> dict:
        request = Request(f"{base}{path}", headers={"Authorization": f"Basic {auth}"})
        with urlopen(request, timeout=5) as response:
            return json.loads(response.read())

    try:
        key = urlencode({"project": service, "ps": 1})
        analysis = get(f"/api/project_analyses/search?{key}")
        issues_query = urlencode({"componentKeys": service, "resolved": "false", "ps": 100})
        issues = get(f"/api/issues/search?{issues_query}")
        gate_query = urlencode({"projectKey": service})
        gate = get(f"/api/qualitygates/project_status?{gate_query}")
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        return {"status": "unavailable", "findings": [], "reason": "SonarQube could not be queried."}

    analyses = analysis.get("analyses", [])
    project_status = gate.get("projectStatus", {})
    findings = sorted(
        ({key: issue.get(key) for key in ("key", "rule", "severity", "type", "message", "line")}
         for issue in issues.get("issues", [])),
        key=lambda issue: (issue.get("severity") or "", issue.get("rule") or "", issue.get("key") or ""),
    )
    return {
        "status": project_status.get("status", "unknown").lower(),
        "sourceCommit": analyses[0].get("revision") if analyses else None,
        "findings": findings,
        "totalFindings": issues.get("total", len(findings)),
    }


def owner_team(service: str) -> str | None:
    """The owner team of a service repository, from its catalog-info.yaml (None if there is none)."""
    if not SERVICE.fullmatch(service):
        raise ValueError("service must be a lowercase repository name")
    import yaml

    base = os.getenv("QUALITY_GIT_URL", "http://gitea.platform-system.svc:3000").rstrip("/")
    try:
        with urlopen(f"{base}/platform/{service}/raw/branch/main/catalog-info.yaml", timeout=5) as response:
            documents = list(yaml.safe_load_all(response.read()))
    except HTTPError as error:
        if error.code == 404:
            return None
        raise RuntimeError(f"The service repository could not be read (HTTP {error.code})") from error
    except (URLError, TimeoutError, yaml.YAMLError) as error:
        raise RuntimeError(f"The service repository could not be read: {error}") from error
    for document in documents:
        if isinstance(document, dict) and document.get("kind") == "Component":
            return str((document.get("spec") or {}).get("owner", "")).split("/")[-1] or None
    return None


def quality_status(service: str) -> dict:
    if not SERVICE.fullmatch(service):
        raise ValueError("service must be a lowercase repository name")
    base = os.getenv("QUALITY_GIT_URL", "http://gitea.platform-system.svc:3000").rstrip("/")
    url = f"{base}/platform/{service}/raw/branch/platform-quality-evidence/.platform/quality/results.json"
    try:
        with urlopen(url, timeout=5) as response:
            result = json.loads(response.read())
    except HTTPError as error:
        if error.code == 404:
            return {"service": service, "status": "unknown", "reason": "No committed quality evidence found."}
        raise RuntimeError(f"Quality evidence request failed with HTTP {error.code}") from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read quality evidence: {error}") from error
    result = {
        "service": service,
        "status": result.get("status", "unknown"),
        "sourceCommit": result.get("sourceCommit"),
        "architecture": result.get("architecture"),
        "profile": result.get("profile"),
        "checks": result.get("checks", []),
        "findings": [check for check in result.get("checks", []) if check.get("status") == "failed"],
    }
    # The evidence branch is the authoritative commit-linked result. Sonar's
    # API adds its detailed current findings for the same explicit project key.
    sonar = _sonar_snapshot(service)
    if sonar is not None:
        result["sonar"] = sonar
    return result


# --- Supply chain: SBOM and known vulnerabilities ------------------------------------

SUPPLY_CHAIN_BRANCH = "platform-supply-chain-evidence"


def _git_base() -> str:
    return os.getenv("QUALITY_GIT_URL", "http://gitea.platform-system.svc:3000").rstrip("/")


def supply_chain_evidence(service: str) -> dict | None:
    """The supply chain gate's results.json of the default branch (None if the pipeline never published one)."""
    if not SERVICE.fullmatch(service):
        raise ValueError("service must be a lowercase repository name")
    url = f"{_git_base()}/platform/{service}/raw/branch/{SUPPLY_CHAIN_BRANCH}/.platform/supply-chain/results.json"
    try:
        with urlopen(url, timeout=5) as response:
            return json.loads(response.read())
    except HTTPError as error:
        if error.code == 404:
            return None
        raise RuntimeError(f"Supply chain evidence request failed with HTTP {error.code}") from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read supply chain evidence: {error}") from error


def supply_chain_status(service: str) -> dict:
    evidence = supply_chain_evidence(service)
    if evidence is None:
        return {"service": service, "status": "unknown",
                "reason": "No supply chain evidence yet: the pipeline publishes it on every push to main."}
    return {
        "service": service,
        "status": evidence.get("status", "unknown"),
        "sourceCommit": evidence.get("sourceCommit"),
        "sbom": {**(evidence.get("sbom") or {}),
                 "url": f"{_git_base()}/platform/{service}/raw/branch/{SUPPLY_CHAIN_BRANCH}/.platform/supply-chain/sbom.cdx.json"},
        "policy": evidence.get("policy"),
        "counts": evidence.get("counts", {}),
        "fixable": evidence.get("fixable", 0),
        "findings": evidence.get("findings", []),
    }


def service_repositories() -> list[str]:
    """Names of the repositories of the platform organization."""
    names, page = [], 1
    while page <= 20:
        try:
            with urlopen(f"{_git_base()}/api/v1/orgs/platform/repos?limit=50&page={page}", timeout=5) as response:
                batch = json.loads(response.read())
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
            raise RuntimeError(f"Could not list the repositories: {error}") from error
        names += [r["name"] for r in batch if isinstance(r, dict) and r.get("name")]
        if len(batch) < 50:
            break
        page += 1
    return sorted(n for n in names if SERVICE.fullmatch(n))
