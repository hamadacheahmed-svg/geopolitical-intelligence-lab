"""Security rules: read-only Supabase access, no secrets in Git, Refinitiv disabled, local-only Neo4j."""

import base64
import json
import re
import subprocess
from pathlib import Path

import httpx
import pytest

from geolab.config import LAB_DIR, ConfigError, load_config
from geolab.engines.neo4j_http import Neo4jHTTP
from geolab.sources import supabase_ro
from geolab.sources.supabase_ro import SupabaseReadOnly, UnsafeKeyError, check_key_is_publishable


def _jwt(role):
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f"{enc({'alg': 'HS256'})}.{enc({'role': role})}.signature"


@pytest.mark.parametrize("key", ["sb_secret_abc123", _jwt("service_role"), _jwt("authenticated"), "", "garbage"])
def test_refuses_anything_but_publishable(key):
    with pytest.raises(UnsafeKeyError):
        check_key_is_publishable(key)


@pytest.mark.parametrize("key,kind", [("sb_publishable_x", "publishable"), (_jwt("anon"), "legacy-anon")])
def test_accepts_publishable(key, kind):
    assert check_key_is_publishable(key) == kind


def test_client_sends_only_get_and_only_allowed_tables(monkeypatch):
    seen = []

    def handler(request):
        seen.append((request.method, request.url.path))
        return httpx.Response(200, json=[{"model_version": "x"}])

    real_client = httpx.Client
    monkeypatch.setattr(supabase_ro.httpx, "Client",
                        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))
    sb = SupabaseReadOnly("https://example.supabase.co", "sb_publishable_x")
    assert len(sb.select("ew_model_versions", {"select": "model_version"})) == 1
    assert {m for m, _ in seen} == {"GET"}
    assert not any(hasattr(sb, name) for name in ("insert", "update", "delete", "upsert", "rpc"))
    with pytest.raises(ValueError):
        sb.select("profiles")  # private research tables are not reachable
    with pytest.raises(ValueError):
        sb.select("ew_forecasts", {"select": "*;drop"})


def test_http_url_rejected():
    with pytest.raises(ValueError):
        SupabaseReadOnly("http://example.supabase.co", "sb_publishable_x")


def test_refinitiv_section_blocks_config(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text("[refinitiv]\napp_key = 'x'\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(cfg)


def test_neo4j_local_only():
    with pytest.raises(ValueError):
        Neo4jHTTP({"url": "http://example.com:7474"}, "pw")


def test_no_secrets_in_tracked_lab_files():
    patterns = [re.compile(r"sb_secret_[A-Za-z0-9_\-]{8,}"), re.compile(r"sb_publishable_[A-Za-z0-9_\-]{8,}"),
                re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}")]
    skip = {".env", "config.toml"}
    for path in LAB_DIR.rglob("*"):
        if path.is_dir() or "workspace" in path.parts or path.name in skip or path.suffix in (".pyc",):
            continue
        if path.name == "test_security.py":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat in patterns:
            assert not pat.search(text), f"possible credential in {path}"


def test_gitignore_covers_local_files():
    ignore = (LAB_DIR / ".gitignore").read_text(encoding="utf-8").split()
    for entry in (".env", "config.toml", "workspace/"):
        assert entry in ignore
