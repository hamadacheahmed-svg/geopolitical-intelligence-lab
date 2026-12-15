"""Automated data validation. Rules return a report; the caller decides whether to stop."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

ISO3 = r"^[A-Z]{3}$"


@dataclass
class ValidationReport:
    name: str
    rows: int
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def raise_if_failed(self) -> None:
        if self.errors:
            raise ValueError(f"Validation failed for {self.name}: " + "; ".join(self.errors))

    def as_dict(self) -> dict:
        return {"name": self.name, "rows": self.rows, "ok": self.ok, "errors": self.errors, "warnings": self.warnings}


def _require(df: pd.DataFrame, cols, rep: ValidationReport) -> bool:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        rep.errors.append(f"missing columns: {missing}")
    return not missing


def validate_forecasts(df: pd.DataFrame) -> ValidationReport:
    rep = ValidationReport("forecasts", len(df))
    if df.empty:
        rep.errors.append("no forecast rows")
        return rep
    if not _require(df, ["iso3", "horizon_days", "probability"], rep):
        return rep
    bad_iso = ~df["iso3"].astype(str).str.match(ISO3)
    if bad_iso.any():
        rep.errors.append(f"{int(bad_iso.sum())} rows with invalid ISO3 codes")
    p = pd.to_numeric(df["probability"], errors="coerce")
    if p.isna().any():
        rep.errors.append(f"{int(p.isna().sum())} missing probabilities")
    if ((p < 0) | (p > 1)).any():
        rep.errors.append("probabilities outside [0, 1]")
    if {"p10", "p90"} <= set(df.columns):
        lo, hi = pd.to_numeric(df["p10"], errors="coerce"), pd.to_numeric(df["p90"], errors="coerce")
        inverted = (lo > hi + 1e-9).sum()
        if inverted:
            rep.errors.append(f"{int(inverted)} rows with p10 > p90")
        outside = ((p < lo - 1e-6) | (p > hi + 1e-6)).sum()
        if outside:
            rep.warnings.append(f"{int(outside)} point forecasts fall outside their own p10-p90 interval")
    dup = df.duplicated(["iso3", "horizon_days"]).sum()
    if dup:
        rep.errors.append(f"{int(dup)} duplicate country-horizon rows")
    return rep


def validate_panel(df: pd.DataFrame, count_cols=("sb_n", "ns_n", "os_n")) -> ValidationReport:
    rep = ValidationReport("country-month panel", len(df))
    if not _require(df, ["iso3", "month", *count_cols], rep):
        return rep
    for c in count_cols:
        v = pd.to_numeric(df[c], errors="coerce")
        if v.isna().any():
            rep.errors.append(f"{c}: {int(v.isna().sum())} missing values")
        if (v < 0).any():
            rep.errors.append(f"{c}: negative counts")
    dup = df.duplicated(["iso3", "month"]).sum()
    if dup:
        rep.errors.append(f"{int(dup)} duplicate country-months")
    lengths = df.groupby("iso3").size()
    if lengths.nunique() > 1:
        rep.warnings.append(f"unequal series lengths across countries ({lengths.min()}-{lengths.max()} months)")
    return rep


def validate_events(df: pd.DataFrame) -> ValidationReport:
    rep = ValidationReport("events", len(df))
    if not _require(df, ["id", "iso3", "latitude", "longitude", "date_start", "type_of_violence"], rep):
        return rep
    if df["id"].duplicated().any():
        rep.errors.append("duplicate event ids")
    lat, lon = pd.to_numeric(df["latitude"]), pd.to_numeric(df["longitude"])
    if ((lat.abs() > 90) | (lon.abs() > 180)).any():
        rep.errors.append("coordinates out of range")
    if not set(df["type_of_violence"].unique()) <= {1, 2, 3}:
        rep.errors.append("unexpected type_of_violence codes")
    if (np.isclose(lat, 0) & np.isclose(lon, 0)).any():
        rep.warnings.append("events at (0, 0): possible missing coordinates")
    return rep
