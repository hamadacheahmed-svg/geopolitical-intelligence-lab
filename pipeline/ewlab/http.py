"""Downloading with caching, retries and provenance (URL, date, checksum)."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

from . import config


class SourceUnavailable(RuntimeError):
    """The source could not be reached or refused the request."""


class NotFound(SourceUnavailable):
    """The requested file does not exist (HTTP 404)."""


@dataclass
class Download:
    url: str
    path: Path
    sha256: str
    bytes: int
    last_modified: str | None  # ISO date from the server, used as publication date
    from_cache: bool


def session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = config.USER_AGENT
    return s


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, name: str, *, max_age_hours: float = 20, retries: int = 3) -> Download:
    """Download url to the cache as `name`; reuse a fresh cached copy."""
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = config.CACHE_DIR / name
    meta = path.with_suffix(path.suffix + ".lastmod")
    if path.exists() and time.time() - path.stat().st_mtime < max_age_hours * 3600:
        lm = meta.read_text().strip() or None if meta.exists() else None
        return Download(url, path, _sha256(path), path.stat().st_size, lm, True)

    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            with session().get(url, stream=True, timeout=config.HTTP_TIMEOUT) as r:
                if r.status_code == 404:
                    raise NotFound(f"{url} returned 404")
                r.raise_for_status()
                tmp = path.with_suffix(path.suffix + ".part")
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                tmp.replace(path)
                lm = r.headers.get("Last-Modified")
                iso = parsedate_to_datetime(lm).date().isoformat() if lm else ""
                meta.write_text(iso)
                return Download(url, path, _sha256(path), path.stat().st_size, iso or None, False)
        except NotFound:
            raise
        except Exception as e:  # network errors, 5xx
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise SourceUnavailable(f"{url}: {last_err}")


def get_json(url: str, params: dict | None = None, *, headers: dict | None = None, retries: int = 3):
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            r = session().get(url, params=params, headers=headers, timeout=config.HTTP_TIMEOUT)
            if r.status_code == 404:
                raise NotFound(f"{url} returned 404")
            if r.status_code in (401, 403):
                raise SourceUnavailable(f"{url} refused access (HTTP {r.status_code})")
            r.raise_for_status()
            return r.json()
        except SourceUnavailable:
            raise
        except Exception as e:
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise SourceUnavailable(f"{url}: {last_err}")
