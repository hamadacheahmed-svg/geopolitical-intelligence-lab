"""GIL's five risk categories (monitoring domains) and the forecast targets inside them.

This is the single registry the pipeline uses to say which domain a target, source or alert
belongs to. The website keeps the reader-facing descriptions in web/lib/gil/coverage.ts; a test
checks that both list the same domain ids in the same order.

A domain moves from "planned" to "partial" to "live" only when its data are collected
automatically, and to a published model only after a pre-registered validation (see
docs/gil/RISK_DOMAINS.md). Adding a target here does NOT publish anything: only targets with
status "production" are forecast by `ewlab run`, and today that is the armed-conflict target alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import config


@dataclass(frozen=True)
class Domain:
    id: str
    title: str
    status: str  # live | partial | planned (same meaning as on the /coverage page)
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class Target:
    id: str
    domain: str
    definition: str
    source: str
    status: str  # production | candidate | idea
    panel_column: str | None = None  # monthly count column in the panel that defines the outcome
    notes: str = ""
    horizons_days: tuple[int, ...] = field(default=tuple(config.HORIZONS))


DOMAINS: tuple[Domain, ...] = (
    Domain("armed-conflict", "Interstate tensions, military escalation and armed conflict", "live",
           ("ucdp-ged", "worldbank-wdi", "vdem", "views", "gdelt-events")),
    Domain("political-violence", "Terrorism, insurgencies and political violence", "partial", ("ucdp-ged",)),
    Domain("regime-instability", "Coups, regime instability and political transitions", "partial", ("powell-thyne", "vdem")),
    Domain("economic-disruption", "Economic crises, sanctions and geopolitical disruption", "partial", ("worldbank-wdi",)),
    Domain("elections-backsliding", "Elections, democratic backsliding and institutional instability", "partial", ("vdem",)),
)

TARGETS: tuple[Target, ...] = (
    Target(config.TARGET_ID, "armed-conflict", config.TARGET_DEFINITION, "ucdp-ged", "production", "sb_n"),
    Target("ucdp-ged-ns-any", "political-violence",
           "At least one UCDP GED event of non-state conflict (type_of_violence = 2) in the country during the "
           "H calendar months after the data cutoff month.", "ucdp-ged", "candidate", "ns_n",
           "Data already collected; needs its own pre-registered validation before any forecast is shown."),
    Target("ucdp-ged-os-any", "political-violence",
           "At least one UCDP GED event of one-sided violence against civilians (type_of_violence = 3) in the "
           "country during the H calendar months after the data cutoff month.", "ucdp-ged", "candidate", "os_n",
           "Data already collected; needs its own pre-registered validation before any forecast is shown."),
    Target("coup-attempt", "regime-instability",
           "At least one coup attempt (successful or failed) in the next calendar year.", "powell-thyne", "idea",
           notes="Phase 3 lab target PI-COUP (ewlab/risk): did not beat persistence in the frozen validation."),
)


def domain(domain_id: str) -> Domain:
    return next(d for d in DOMAINS if d.id == domain_id)


def production_targets() -> list[Target]:
    return [t for t in TARGETS if t.status == "production"]


def validate_registry() -> list[str]:
    """Problems in the registry (empty list = consistent)."""
    ids = [d.id for d in DOMAINS]
    errs = [f"duplicate domain {i}" for i in set(ids) if ids.count(i) > 1]
    for t in TARGETS:
        if t.domain not in ids:
            errs.append(f"target {t.id} names unknown domain {t.domain}")
        if t.status == "production" and domain(t.domain).status != "live":
            errs.append(f"production target {t.id} is in a domain that is not live")
    prod = production_targets()
    if [t.id for t in prod] != [config.TARGET_ID]:
        errs.append(f"production targets {[t.id for t in prod]} differ from the approved {config.TARGET_ID}")
    return errs
