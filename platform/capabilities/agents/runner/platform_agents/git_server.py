"""What the runner does in the Git server (Gitea in the kit), with the
agent's own account: clone, push its branch, open a pull request, review one.

The model never calls this: the runner does, after the agent finishes, so an
agent cannot push to the default branch or merge whatever it decides.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote


class GitServerError(RuntimeError):
    pass


@dataclass
class GitServer:
    api_url: str
    public_url: str
    owner: str
    username: str
    password: str

    @classmethod
    def from_environment(cls) -> "GitServer":
        api = os.environ.get("GIT_API_URL", "http://gitea.platform-system.svc:3000").rstrip("/")
        return cls(api_url=api, public_url=os.environ.get("GIT_URL", api).rstrip("/"),
                   owner=os.environ.get("GIT_OWNER", "platform"),
                   username=os.environ.get("GIT_USERNAME", ""), password=os.environ.get("GIT_PASSWORD", ""))

    def _request(self, method: str, path: str, body: Any = None, raw: bool = False) -> Any:
        token = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
        request = urllib.request.Request(
            f"{self.api_url}/api/v1{path}", method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = response.read()
                if raw:
                    return payload.decode(errors="replace")
                return json.loads(payload) if payload else None
        except urllib.error.HTTPError as err:
            if err.code == 404 and method == "GET":
                return None
            detail = err.read().decode(errors="replace")[:300]
            raise GitServerError(f"{method} {path} answered {err.code}: {detail}") from err
        except urllib.error.URLError as err:
            raise GitServerError(f"The Git server is not reachable: {err.reason}") from err

    def _repo(self, repository: str) -> str:
        return f"/repos/{self.owner}/{quote(repository)}"

    def web_url(self, path: str) -> str:
        """A Git server URL as people open it (the internal address becomes the public one)."""
        return path.replace(self.api_url, self.public_url, 1)

    def _remote(self, repository: str) -> str:
        scheme, rest = self.api_url.split("://", 1)
        return (f"{scheme}://{quote(self.username, safe='')}:{quote(self.password, safe='')}@{rest}/"
                f"{self.owner}/{quote(repository)}.git")

    def git(self, cwd: Path, *args: str, author: tuple[str, str] | None = None) -> str:
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "HOME": str(cwd.parent)}
        if author:
            env.update(GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1],
                       GIT_COMMITTER_NAME=author[0], GIT_COMMITTER_EMAIL=author[1])
        result = subprocess.run(["git", "-c", "credential.helper=", *args], cwd=cwd, env=env,
                                capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            output = (result.stderr or result.stdout).replace(self.password, "***") if self.password else \
                (result.stderr or result.stdout)
            raise GitServerError(f"git {args[0]} failed: {output.strip()[:300]}")
        return result.stdout

    # --- Repositories ---------------------------------------------------------------

    def repository(self, repository: str) -> dict[str, Any]:
        return self._request("GET", self._repo(repository))

    def raw_file(self, repository: str, path: str, ref: str) -> str | None:
        """A file of a branch, or None if the branch or the file does not exist."""
        return self._request("GET", f"{self._repo(repository)}/raw/{quote(path)}?ref={quote(ref, safe='')}", raw=True)

    def clone(self, repository: str, target: Path, ref: str | None = None) -> None:
        self.git(target.parent, "clone", "-q", "--depth", "50", *(["--branch", ref] if ref else []),
                 self._remote(repository), target.name)

    def push_branch(self, workdir: Path, repository: str, branch: str, message: str,
                    author: tuple[str, str]) -> None:
        self.git(workdir, "checkout", "-q", "-b", branch)
        self.git(workdir, "add", "-A")
        self.git(workdir, "commit", "-q", "-m", message, author=author)
        self.git(workdir, "push", "-q", self._remote(repository), f"HEAD:refs/heads/{branch}")

    # --- Pull requests ----------------------------------------------------------------

    def open_pull_request(self, repository: str, branch: str, base: str, title: str, body: str) -> dict[str, Any]:
        pull = self._request("POST", f"{self._repo(repository)}/pulls",
                             {"head": branch, "base": base, "title": title, "body": body})
        return {"number": pull["number"], "url": self.web_url(pull["html_url"])}

    def pull_request(self, repository: str, number: int) -> dict[str, Any]:
        return self._request("GET", f"{self._repo(repository)}/pulls/{int(number)}")

    def pull_request_diff(self, repository: str, number: int) -> str:
        return self._request("GET", f"{self._repo(repository)}/pulls/{int(number)}.diff", raw=True)

    def review(self, repository: str, number: int, body: str, event: str,
               comments: list[dict[str, Any]]) -> dict[str, Any]:
        review = self._request("POST", f"{self._repo(repository)}/pulls/{int(number)}/reviews", {
            "body": body, "event": event,
            "comments": [{"path": c["path"], "body": c["body"], "new_position": int(c["line"])} for c in comments],
        })
        pull = self.pull_request(repository, number)
        return {"id": review.get("id"), "url": self.web_url(pull["html_url"]) + "/files"}
