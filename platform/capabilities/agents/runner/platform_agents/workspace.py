"""The repository as the agent sees it: the only thing it can read and write.

The agent has no shell, no network and no Git: it lists, reads, searches and
(when its definition allows it) writes files inside the checkout, outside
.git and outside the paths its definition protects. The runner, not the
model, commits and pushes.
"""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

MAX_LIST = 400
MAX_READ_LINES = 1500
MAX_READ_BYTES = 200_000
MAX_MATCHES = 150
MAX_WRITE_BYTES = 400_000
SKIP_DIRS = {".git", "node_modules", "target", "build", "dist", ".gradle", ".idea", "__pycache__"}


class Refused(Exception):
    """The workspace refused the operation; the message tells the agent why."""


@dataclass
class Workspace:
    root: Path
    write_allowed: bool = False
    protected: tuple[str, ...] = ()
    max_changed_files: int = 0
    changed: set[str] = field(default_factory=set)
    # When set, the only paths it may write (glob patterns); protected still wins.
    writable: tuple[str, ...] = ()

    def _path(self, relative: str, must_exist: bool = True) -> tuple[str, Path]:
        clean = PurePosixPath(str(relative or ".").strip().lstrip("/"))
        if any(part == ".." for part in clean.parts):
            raise Refused(f"{relative}: paths must stay inside the repository.")
        if clean.parts and clean.parts[0] == ".git":
            raise Refused(f"{relative}: .git is not part of the workspace.")
        target = (self.root / clean).resolve()
        if target != self.root.resolve() and self.root.resolve() not in target.parents:
            raise Refused(f"{relative}: paths must stay inside the repository.")
        if must_exist and not target.exists():
            raise Refused(f"{relative}: there is no such file or directory.")
        return str(clean), target

    def _files(self, base: Path):
        for path in sorted(base.rglob("*")):
            relative = path.relative_to(self.root)
            if any(part in SKIP_DIRS for part in relative.parts) or not path.is_file():
                continue
            yield relative.as_posix()

    # --- Reading ----------------------------------------------------------------

    def list_files(self, path: str = ".") -> str:
        _, target = self._path(path)
        if target.is_file():
            return path
        files = list(self._files(target))
        shown = files[:MAX_LIST]
        more = f"\n... and {len(files) - MAX_LIST} more files: list a subdirectory." if len(files) > MAX_LIST else ""
        return "\n".join(shown) + more if shown else "(empty)"

    def read_file(self, path: str, start_line: int = 1, end_line: int = 0) -> str:
        clean, target = self._path(path)
        if target.is_dir():
            raise Refused(f"{path} is a directory: use list_files.")
        data = target.read_bytes()
        if b"\0" in data[:4000]:
            return f"{clean} is a binary file ({len(data)} bytes)."
        lines = data[:MAX_READ_BYTES].decode(errors="replace").splitlines()
        start = max(1, int(start_line or 1))
        end = int(end_line or 0) or start + MAX_READ_LINES - 1
        end = min(end, len(lines), start + MAX_READ_LINES - 1)
        body = "\n".join(f"{n:5} {lines[n - 1]}" for n in range(start, end + 1))
        note = f"\n(lines {start}-{end} of {len(lines)}; ask for more with start_line)" if end < len(lines) else ""
        return (body or "(empty file)") + note

    def search(self, pattern: str, path: str = ".") -> str:
        try:
            regex = re.compile(pattern)
        except re.error as err:
            raise Refused(f"Not a valid regular expression: {err}") from err
        _, target = self._path(path)
        matches = []
        for relative in ([PurePosixPath(path).as_posix()] if target.is_file() else self._files(target)):
            try:
                text = (self.root / relative).read_text(errors="replace")
            except OSError:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if regex.search(line):
                    matches.append(f"{relative}:{number}: {line.strip()[:200]}")
                    if len(matches) >= MAX_MATCHES:
                        return "\n".join(matches) + "\n... more matches: narrow the pattern or the path."
        return "\n".join(matches) or "No matches."

    # --- Writing ----------------------------------------------------------------

    def _check_write(self, clean: str) -> None:
        if not self.write_allowed:
            raise Refused("This agent does not change the repository.")
        if self.writable and not any(fnmatch.fnmatchcase(clean, p.replace("**", "*")) for p in self.writable):
            raise Refused(f"{clean}: this agent only writes {', '.join(self.writable)}. Mention in the summary "
                          "what should change elsewhere.")
        for pattern in self.protected:
            # fnmatch's * also crosses "/", so "src/main/**" covers every file under it.
            if fnmatch.fnmatchcase(clean, pattern.replace("**", "*")):
                raise Refused(f"{clean} is protected for this agent ({pattern}): leave it as it is and mention "
                              "in the summary what should change there.")
        if clean not in self.changed and len(self.changed) >= self.max_changed_files:
            raise Refused(f"This agent changes at most {self.max_changed_files} files. Stop here and explain in "
                          "the summary what is left.")

    def write_file(self, path: str, content: str) -> str:
        clean, target = self._path(path, must_exist=False)
        if target.is_dir():
            raise Refused(f"{path} is a directory.")
        self._check_write(clean)
        data = content.encode()
        if len(data) > MAX_WRITE_BYTES:
            raise Refused(f"{path}: files over {MAX_WRITE_BYTES} bytes are not written by agents.")
        target.parent.mkdir(parents=True, exist_ok=True)
        existed = target.exists()
        target.write_bytes(data)
        self.changed.add(clean)
        return f"{'Updated' if existed else 'Created'} {clean} ({len(content.splitlines())} lines)."

    def delete_file(self, path: str) -> str:
        clean, target = self._path(path)
        if target.is_dir():
            raise Refused(f"{path} is a directory: delete its files one by one.")
        self._check_write(clean)
        target.unlink()
        self.changed.add(clean)
        return f"Deleted {clean}."
