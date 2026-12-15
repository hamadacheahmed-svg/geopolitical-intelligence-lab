"""Local Neo4j through its HTTP Query API (Neo4j 5.x and later), so no driver install is needed.

Only localhost is accepted: the lab's graph database is a private working copy, never a server.
"""

from __future__ import annotations

from urllib.parse import urlparse

import httpx

from .base import EngineError, EngineUnavailable

NAME = "Neo4j"


class Neo4jHTTP:
    def __init__(self, cfg: dict, password: str | None, timeout: float = 60.0):
        url = cfg.get("url", "http://localhost:7474")
        if urlparse(url).hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("The lab only connects to a local Neo4j database.")
        if not password:
            raise EngineUnavailable("Neo4j: set NEO4J_PASSWORD in lab/.env (see lab/README.md).")
        self.db = cfg.get("database", "neo4j")
        self.client = httpx.Client(base_url=url, auth=(cfg.get("user", "neo4j"), password), timeout=timeout)

    def ping(self) -> dict:
        try:
            r = self.client.get("/")
        except httpx.HTTPError as exc:
            raise EngineUnavailable(f"Neo4j is not running at {self.client.base_url} ({exc}).") from exc
        r.raise_for_status()
        return r.json()

    def query(self, statement: str, parameters: dict | None = None) -> list[dict]:
        r = self.client.post(f"/db/{self.db}/query/v2",
                             json={"statement": statement, "parameters": parameters or {}})
        if r.status_code == 401:
            raise EngineUnavailable("Neo4j rejected the password in lab/.env.")
        body = r.json()
        if r.status_code >= 400 or body.get("errors"):
            raise EngineError(f"Neo4j query failed: {body.get('errors') or r.text[:300]}")
        data = body.get("data", {})
        fields = data.get("fields", [])
        return [dict(zip(fields, row)) for row in data.get("values", [])]

    def close(self) -> None:
        self.client.close()
