"""Licence checks for the historical database.

Every source in `sources.json` carries a licence *class*. This module turns that class into a
decision for each way GIL might use the data. It is a guard rail, not legal advice: a class of
"unknown" always means "ask the owner first", and any decision for commercial use should be
confirmed in writing with the data owner.

Uses
  internal_research  build and validate models inside the lab; nothing published
  publish_derived    publish aggregated results (scores, charts, model outputs) on GIL's free site
  redistribute_raw   publish or share the records themselves (database tables, API, downloads)
  commercial         any of the above as part of a paid service
"""

from __future__ import annotations

from dataclasses import dataclass

USES = ("internal_research", "publish_derived", "redistribute_raw", "commercial")
ALLOWED, CONDITIONS, ASK, BLOCKED = "allowed", "allowed-with-conditions", "ask-owner", "blocked"

CLASSES = {
    # class: {use: (decision, note)}
    "open-commercial": {
        "internal_research": (ALLOWED, "attribution"),
        "publish_derived": (ALLOWED, "attribution"),
        "redistribute_raw": (ALLOWED, "attribution; keep the licence notice"),
        "commercial": (ALLOWED, "attribution"),
    },
    "open-sharealike": {
        "internal_research": (ALLOWED, "attribution"),
        "publish_derived": (CONDITIONS, "derived data must carry the same share-alike licence"),
        "redistribute_raw": (CONDITIONS, "same share-alike licence; attribution"),
        "commercial": (CONDITIONS, "allowed, but derived data stay share-alike (cannot be made proprietary)"),
    },
    "noncommercial-public": {
        "internal_research": (ALLOWED, "attribution"),
        "publish_derived": (CONDITIONS, "only while GIL's outputs are free and non-commercial"),
        "redistribute_raw": (ASK, "check the owner's terms on redistribution"),
        "commercial": (BLOCKED, "the terms forbid commercial use"),
    },
    "research-only": {
        "internal_research": (CONDITIONS, "non-commercial research; cite as the owner asks"),
        "publish_derived": (ASK, "publishing even aggregated results needs the owner's terms or permission"),
        "redistribute_raw": (BLOCKED, "the terms forbid passing the data on"),
        "commercial": (BLOCKED, "the terms forbid commercial use"),
    },
    "restricted": {
        "internal_research": (ASK, "needs an account and acceptance of the owner's terms"),
        "publish_derived": (ASK, "depends on the account type"),
        "redistribute_raw": (BLOCKED, "redistribution restricted"),
        "commercial": (ASK, "needs a commercial agreement"),
    },
    "unknown": {
        "internal_research": (CONDITIONS, "academic use with citation; confirm the terms before relying on it"),
        "publish_derived": (ASK, "licence not stated: confirm with the owner first"),
        "redistribute_raw": (ASK, "licence not stated: confirm with the owner first"),
        "commercial": (ASK, "licence not stated: confirm with the owner first"),
    },
}

# Per-source exceptions where the owner's terms say more than the class does.
OVERRIDES = {
    # GTD terms section 3.1 exclude 'publication of analysis or visualization of the data for
    # non-commercial purposes' from the ban on public posting.
    ("gtd", "publish_derived"): (CONDITIONS, "non-commercial analysis and visualisation only, never the records"),
}


@dataclass(frozen=True)
class Decision:
    source: str
    use: str
    decision: str
    note: str
    licence: str
    verified: bool

    @property
    def ok(self) -> bool:
        return self.decision in (ALLOWED, CONDITIONS)


def check(source: dict, use: str) -> Decision:
    if use not in USES:
        raise ValueError(f"unknown use {use!r}; choose from {USES}")
    lic = source["licence"]
    cls = lic["class"]
    if cls not in CLASSES:
        raise ValueError(f"{source['id']}: unknown licence class {cls!r}")
    decision, note = OVERRIDES.get((source["id"], use), CLASSES[cls][use])
    # An unverified licence never allows more than internal research.
    if not lic.get("verified") and use != "internal_research" and decision in (ALLOWED, CONDITIONS):
        decision, note = ASK, "licence not yet verified on the owner's page: " + note
    return Decision(source["id"], use, decision, note, lic["name"], bool(lic.get("verified")))


def audit(sources: list[dict], use: str) -> list[Decision]:
    return [check(s, use) for s in sources]


def require(sources: list[dict], ids: list[str], use: str) -> None:
    """Raise if any of `ids` may not be used for `use`. Call this before publishing anything."""
    by_id = {s["id"]: s for s in sources}
    bad = [check(by_id[i], use) for i in ids if not check(by_id[i], use).ok]
    if bad:
        raise PermissionError("; ".join(f"{d.source}: {d.decision} ({d.note})" for d in bad))


# ------------------------------------------------------------------ environments (Med, 18 Dec 2026)
CORE, RESEARCH, HOLD = "core", "research-only environment", "on hold until licence confirmed"


def environment(source: dict) -> str:
    """Where a source may live, following Med's decisions of 18 December 2026:

    * core: the licence is verified and allows commercial use (and redistribution where GIL would
      need it). Only these may be dependencies of the core forecasting system and database.
    * research-only environment: the verified terms permit non-commercial research but not
      commercial use or redistribution. Kept outside the core, never in products.
    * on hold: the licence is unverified or not stated, or access needs an account. Not used
      anywhere until the owner's terms are confirmed in writing.
    """
    lic = source["licence"]
    if not lic.get("verified"):
        return HOLD
    if check(source, "commercial").ok:
        return CORE
    if lic["class"] in ("research-only", "noncommercial-public") and check(source, "internal_research").ok:
        return RESEARCH
    return HOLD
