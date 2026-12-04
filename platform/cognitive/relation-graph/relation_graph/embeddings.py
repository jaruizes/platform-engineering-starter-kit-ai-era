"""Embeddings for questions by meaning ("¿qué se encarga del stock?").

Optional: with EMBEDDINGS_API_KEY (Voyage AI, the embeddings Anthropic
recommends) every node's text gets a vector and FalkorDB a vector index.
Without it, the graph is still searched by text (full-text index), and the
assistant or the agent that asks reasons over the descriptions it gets back.
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Protocol

DEFAULT_MODEL = "voyage-4-lite"


class Embedder(Protocol):
    model: str

    def embed(self, texts: list[str], query: bool = False) -> list[list[float]]: ...


class VoyageEmbedder:
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL,
                 url: str = "https://api.voyageai.com/v1/embeddings") -> None:
        self.api_key, self.model, self.url = api_key, model, url

    def embed(self, texts: list[str], query: bool = False) -> list[list[float]]:
        request = urllib.request.Request(self.url, method="POST", data=json.dumps({
            "input": texts, "model": self.model, "input_type": "query" if query else "document",
        }).encode(), headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read())["data"]
        return [item["embedding"] for item in sorted(data, key=lambda d: d["index"])]


def from_environment() -> Embedder | None:
    key = os.environ.get("EMBEDDINGS_API_KEY")
    return VoyageEmbedder(key, os.environ.get("EMBEDDINGS_MODEL", DEFAULT_MODEL)) if key else None
