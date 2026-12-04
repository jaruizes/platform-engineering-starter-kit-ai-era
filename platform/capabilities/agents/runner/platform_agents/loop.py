"""The agent loop: Claude with the tools of the workspace, until it finishes.

The tools are the only way the agent acts. It finishes by calling its output
tool (open_pull_request or submit_review); the runner then does what that
output means in the Git server. Everything is bounded: turns, files changed,
bytes read and written.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Callable

from .definition import AgentDefinition
from .workspace import Refused, Workspace

DEFAULT_MODEL = "claude-opus-5-5"
# Estimated price per million tokens (USD) of the default model, to show the
# cost of each task. Overridable for another model or a negotiated price.
PRICES = {
    "input": float(os.environ.get("AGENT_PRICE_INPUT", "4")),
    "output": float(os.environ.get("AGENT_PRICE_OUTPUT", "20")),
    "cache_read": float(os.environ.get("AGENT_PRICE_CACHE_READ", "0.2")),
    "cache_write": float(os.environ.get("AGENT_PRICE_CACHE_WRITE", "5")),
}


class AgentFailed(RuntimeError):
    """The agent could not finish; the message says why."""


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    # The models that answered, in order (with server-side fallback another model may answer a turn).
    models: list[str] = field(default_factory=list)

    def served_by(self, model: str | None) -> None:
        if model and model not in self.models:
            self.models.append(model)

    def add(self, usage: Any) -> None:
        self.input_tokens += getattr(usage, "input_tokens", 0) or 0
        self.output_tokens += getattr(usage, "output_tokens", 0) or 0
        self.cache_read_tokens += getattr(usage, "cache_read_input_tokens", 0) or 0
        self.cache_write_tokens += getattr(usage, "cache_creation_input_tokens", 0) or 0

    def describe(self) -> dict[str, Any]:
        cost = (self.input_tokens * PRICES["input"] + self.output_tokens * PRICES["output"]
                + self.cache_read_tokens * PRICES["cache_read"]
                + self.cache_write_tokens * PRICES["cache_write"]) / 1_000_000
        return {"inputTokens": self.input_tokens, "outputTokens": self.output_tokens,
                "cacheReadTokens": self.cache_read_tokens, "cacheWriteTokens": self.cache_write_tokens,
                "estimatedCostUsd": round(cost, 3), "models": list(self.models)}


@dataclass
class Outcome:
    output: str                            # pull-request | review
    title: str = ""
    summary: str = ""
    verdict: str = ""                      # review: comment | request_changes
    comments: list[dict[str, Any]] = field(default_factory=list)
    turns: int = 0
    usage: Usage = field(default_factory=Usage)


def _tool(name: str, description: str, properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"name": name, "description": description, "strict": True,
            "input_schema": {"type": "object", "properties": properties, "required": required,
                             "additionalProperties": False}}


PATH = {"type": "string", "description": "Path relative to the repository root."}

READ_TOOLS = [
    _tool("list_files", "Lists the files under a directory of the repository (recursively).",
          {"path": {**PATH, "description": "Directory relative to the repository root; '.' for all."}}, ["path"]),
    _tool("read_file", "Reads a file of the repository, with line numbers. Long files come in pages.",
          {"path": PATH, "start_line": {"type": "integer", "description": "First line, from 1."}},
          ["path", "start_line"]),
    _tool("search", "Searches the repository with a regular expression (Python syntax), line by line.",
          {"pattern": {"type": "string"},
           "path": {**PATH, "description": "Directory or file to search; '.' for all."}}, ["pattern", "path"]),
]
WRITE_TOOLS = [
    _tool("write_file", "Creates or replaces a file of the repository with the whole new content.",
          {"path": PATH, "content": {"type": "string", "description": "The complete content of the file."}},
          ["path", "content"]),
    _tool("delete_file", "Deletes a file of the repository.", {"path": PATH}, ["path"]),
]
OPEN_PULL_REQUEST = _tool(
    "open_pull_request",
    "Finishes your work: the platform commits every change you made on a new branch and opens a pull request "
    "with this title and summary. Call it once, at the end.",
    {"title": {"type": "string", "description": "Title of the pull request, imperative, under 70 characters."},
     "summary": {"type": "string", "description": "Description of the pull request for the reviewer, Markdown."}},
    ["title", "summary"])
SUBMIT_REVIEW = _tool(
    "submit_review",
    "Finishes your work: the platform posts this review on the pull request. Call it once, at the end.",
    {"summary": {"type": "string", "description": "The review's summary for the person who decides, Markdown."},
     "verdict": {"type": "string", "enum": ["comment", "request_changes"]},
     "comments": {"type": "array", "description": "Comments on lines of the new version of changed files.",
                  "items": {"type": "object", "additionalProperties": False,
                            "required": ["path", "line", "severity", "body"],
                            "properties": {"path": PATH,
                                           "line": {"type": "integer", "description": "Line in the new file."},
                                           "severity": {"type": "string", "enum": ["blocking", "suggestion"]},
                                           "body": {"type": "string"}}}}},
    ["summary", "verdict", "comments"])


def tools_for(definition: AgentDefinition) -> list[dict[str, Any]]:
    finish = OPEN_PULL_REQUEST if definition.output == "pull-request" else SUBMIT_REVIEW
    return READ_TOOLS + (WRITE_TOOLS if definition.write else []) + [finish]


def _execute(workspace: Workspace, name: str, arguments: dict[str, Any]) -> str:
    if name == "list_files":
        return workspace.list_files(arguments.get("path") or ".")
    if name == "read_file":
        return workspace.read_file(arguments["path"], arguments.get("start_line") or 1)
    if name == "search":
        return workspace.search(arguments["pattern"], arguments.get("path") or ".")
    if name == "write_file":
        return workspace.write_file(arguments["path"], arguments["content"])
    if name == "delete_file":
        return workspace.delete_file(arguments["path"])
    raise Refused(f"There is no tool {name}.")


def run(client: Any, definition: AgentDefinition, workspace: Workspace, system: str, task: str,
        model: str = DEFAULT_MODEL, first_party: bool = True,
        log: Callable[[str], None] = print) -> Outcome:
    tools = tools_for(definition)
    finish_tool = tools[-1]["name"]
    messages: list[dict[str, Any]] = [{"role": "user", "content": task}]
    usage = Usage()
    params: dict[str, Any] = {
        "model": model, "max_tokens": 16000, "system": system, "tools": tools,
        "thinking": {"type": "adaptive"}, "output_config": {"effort": definition.effort},
        # The system prompt, the tools and the conversation so far are cached between turns.
        "cache_control": {"type": "ephemeral"},
    }
    if first_party:
        # If the model declines, the API retries on another model in the same call.
        params.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    log(f"Model: {model}" + (" (Anthropic API)" if first_party else " (Amazon Bedrock)"))
    reminders = 0
    for turn in range(1, definition.max_turns + 1):
        response = client.beta.messages.create(messages=messages, **params)
        usage.add(response.usage)
        usage.served_by(getattr(response, "model", None))
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "refusal":
            raise AgentFailed("The model declined this task.")
        calls = [block for block in response.content if block.type == "tool_use"]
        for block in response.content:
            if block.type == "text" and block.text.strip():
                log(f"[turn {turn}] {block.text.strip()[:300]}")
        if not calls:
            if response.stop_reason == "max_tokens":
                messages.append({"role": "user", "content": "Continue."})
                continue
            reminders += 1
            if reminders > 2:
                raise AgentFailed(f"The agent stopped without calling {finish_tool}.")
            messages.append({"role": "user", "content": f"You have not finished: when you are done, call "
                                                         f"{finish_tool}."})
            continue
        results, finished = [], None
        for call in calls:
            arguments = call.input if isinstance(call.input, dict) else json.loads(call.input or "{}")
            if call.name == finish_tool:
                finished = arguments
                results.append({"type": "tool_result", "tool_use_id": call.id, "content": "Received."})
                continue
            log(f"[turn {turn}] {call.name} {json.dumps({k: v for k, v in arguments.items() if k != 'content'})}")
            try:
                results.append({"type": "tool_result", "tool_use_id": call.id,
                                "content": _execute(workspace, call.name, arguments)})
            except (Refused, KeyError, TypeError, ValueError) as refused:
                results.append({"type": "tool_result", "tool_use_id": call.id, "content": f"Error: {refused}",
                                "is_error": True})
        messages.append({"role": "user", "content": results})
        if finished is not None:
            if finish_tool == "open_pull_request":
                return Outcome("pull-request", title=finished["title"].strip()[:120],
                               summary=finished["summary"], turns=turn, usage=usage)
            return Outcome("review", summary=finished["summary"], verdict=finished["verdict"],
                           comments=finished.get("comments") or [], turns=turn, usage=usage)
    raise AgentFailed(f"The agent did not finish in {definition.max_turns} turns.")
