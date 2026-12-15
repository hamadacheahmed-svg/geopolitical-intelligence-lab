"""Settings: lab/config.toml (falls back to config.example.toml) plus lab/.env for secrets."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = LAB_DIR.parent


class ConfigError(RuntimeError):
    pass


def _read_env_file(path: Path) -> dict[str, str]:
    """Minimal .env reader (KEY=value lines). Values are never logged."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


@dataclass
class Config:
    data: dict
    env: dict[str, str] = field(repr=False)
    source: Path
    snapshot_override: Path | None = None  # used by `geolab reproduce` to run on archived inputs

    @property
    def workspace(self) -> Path:
        return (LAB_DIR / self.data.get("paths", {}).get("workspace", "workspace")).resolve()

    @property
    def snapshot_dir(self) -> Path:
        if self.snapshot_override is not None:
            return self.snapshot_override
        return (REPO_DIR / self.data.get("paths", {}).get("snapshot", "data/early-warning")).resolve()

    @property
    def timeout(self) -> int:
        return int(self.data.get("run", {}).get("timeout", 900))

    def engine(self, name: str) -> dict:
        return dict(self.data.get("engines", {}).get(name, {}))

    def secret(self, key: str) -> str | None:
        """Environment variables win over lab/.env."""
        return os.environ.get(key) or self.env.get(key) or None


def load_config(path: Path | None = None) -> Config:
    if path is None and os.environ.get("GEOLAB_CONFIG"):
        path = Path(os.environ["GEOLAB_CONFIG"])  # e.g. config.ci.toml on GitHub Actions
    if path is None:
        path = LAB_DIR / "config.toml"
        if not path.exists():
            path = LAB_DIR / "config.example.toml"
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    if "refinitiv" in data or "refinitiv" in data.get("engines", {}):
        # Requirement 9: no Refinitiv data until the University Library confirms the licence.
        raise ConfigError(
            "Refinitiv/LSEG is disabled in the lab until the licence is confirmed in writing. "
            "Remove the [refinitiv] section from the config."
        )
    return Config(data=data, env=_read_env_file(LAB_DIR / ".env"), source=path)
