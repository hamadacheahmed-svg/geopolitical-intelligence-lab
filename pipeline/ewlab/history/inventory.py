"""The historical data-source inventory: load, validate and render `sources.json`.

`sources.json` is the single record. The Markdown table in docs/gil/history/INVENTORY.md is
generated from it (`python -m ewlab.history inventory --markdown FILE`) and a test checks the
two agree, so the document cannot drift from the data.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import licence

PATH = Path(__file__).with_name("sources.json")

GIL_CATEGORIES = {
    "PI": "Political instability",
    "IS": "Interstate tensions",
    "PV": "Terrorism and political violence",
    "EC": "Economic and geopolitical crises",
    "EL": "Elections and democracy",
}
TIERS = {
    "A": "Integrate: open licence and reliable",
    "B": "Integrate for lab research; confirm licence before publishing",
    "C": "Internal research only (non-commercial or no-redistribution terms)",
    "D": "Not used now",
}
COVERAGE_STATUS = ("observed-in-gil", "stated-on-page", "unverified")
REQUIRED = ("id", "name", "owner", "categories", "themes", "unit", "coverage", "geography", "variables",
            "update", "access", "licence", "quality", "gil_use", "tier", "citation")


def load(path: Path = PATH) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["sources"]


def problems(sources: list[dict]) -> list[str]:
    """Schema and honesty checks. Returns a list of problems (empty = valid)."""
    out, seen = [], set()
    for s in sources:
        sid = s.get("id", "?")
        for k in REQUIRED:
            if k not in s or s[k] in ("", []):
                out.append(f"{sid}: missing {k}")
        if sid in seen:
            out.append(f"{sid}: duplicate id")
        seen.add(sid)
        for c in s.get("categories", []):
            if c not in GIL_CATEGORIES:
                out.append(f"{sid}: unknown category {c}")
        if s.get("tier") not in TIERS:
            out.append(f"{sid}: unknown tier {s.get('tier')}")
        cov = s.get("coverage", {})
        if cov.get("status") not in COVERAGE_STATUS:
            out.append(f"{sid}: coverage status must be one of {COVERAGE_STATUS}")
        if cov.get("start") and cov.get("end") and cov["start"] > cov["end"]:
            out.append(f"{sid}: coverage start after end")
        if cov.get("status") == "stated-on-page" and not s.get("evidence"):
            out.append(f"{sid}: 'stated-on-page' needs an evidence entry (URL and date checked)")
        lic = s.get("licence", {})
        if lic.get("class") not in licence.CLASSES:
            out.append(f"{sid}: unknown licence class {lic.get('class')}")
        if lic.get("verified") and not lic.get("evidence"):
            out.append(f"{sid}: a verified licence needs its evidence")
        # Tier A means GIL may publish derived results: the licence must allow it.
        if s.get("tier") == "A" and not licence.check(s, "publish_derived").ok:
            out.append(f"{sid}: tier A needs a verified licence that allows publishing derived results")
        if s.get("tier") == "C" and lic.get("class") in ("open-commercial",):
            out.append(f"{sid}: tier C with an open licence: promote it")
    return out


def _years(c: dict) -> str:
    a, b = c.get("start"), c.get("end")
    return f"{a if a is not None else '?'}–{b if b is not None else '?'}"


def window_share(c: dict, lo: int = 1926, hi: int = 2026) -> float:
    """Share of the 1926–2026 window the stated coverage spans (0 if unknown)."""
    a, b = c.get("start"), c.get("end") or hi
    if a is None:
        return 0.0
    return max(0, min(b, hi) - max(a, lo) + 1) / (hi - lo + 1)


def to_markdown(sources: list[dict]) -> str:
    def esc(x):
        return str(x).replace("|", "/").replace("\n", " ")

    lines = ["<!-- Generated from pipeline/ewlab/history/sources.json. Do not edit by hand: "
             "run `python -m ewlab.history inventory --markdown <file>`. -->", ""]
    lines += ["## Summary by GIL risk category", "",
              "| Category | Sources | Earliest stated year | Sources reaching back to 1926 |",
              "| --- | --- | --- | --- |"]
    for code, label in GIL_CATEGORIES.items():
        ss = [s for s in sources if code in s["categories"]]
        starts = [s["coverage"]["start"] for s in ss if s["coverage"].get("start") is not None]
        early = [s["id"] for s in ss if (s["coverage"].get("start") or 9999) <= 1926]
        lines.append(f"| {label} | {len(ss)} | {min(starts) if starts else '?'} | {', '.join(early) or 'none'} |")
    lines += ["", "## Licence position for each use", "",
              "Environment follows Med's decision of 18 December 2026: only verified commercial licences in the core; "
              "verified non-commercial research terms in a separate research environment; everything else on hold.", "",
              "| Source | Licence | Verified | Environment | Internal research | Publish derived | Redistribute raw | Commercial |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in sources:
        ds = [licence.check(s, u).decision for u in licence.USES]
        lines.append(f"| {s['id']} | {esc(s['licence']['name'])} | {'yes' if s['licence'].get('verified') else 'no'} | "
                     f"{licence.environment(s)} | " + " | ".join(ds) + " |")
    lines += ["", "## Sources", ""]
    for tier, label in TIERS.items():
        ss = [s for s in sources if s["tier"] == tier]
        if not ss:
            continue
        lines += [f"### Tier {tier}: {label}", ""]
        for s in ss:
            c = s["coverage"]
            lines += [f"#### {s['name']} (`{s['id']}`)", "",
                      f"- **Owner:** {s['owner']}" + (f" ({s['url']})" if s.get("url") else ""),
                      f"- **Coverage:** {_years(c)} ({c['status']}). {c.get('note', '')}",
                      f"- **Unit and geography:** {s['unit']}; {s['geography']}",
                      f"- **GIL categories:** {', '.join(GIL_CATEGORIES[x] for x in s['categories'])}",
                      f"- **Variables:** {'; '.join(s['variables'])}",
                      f"- **Updates:** {s['update']}. **Access:** {s['access']}",
                      f"- **Licence:** {s['licence']['name']} (class `{s['licence']['class']}`, "
                      f"{'verified' if s['licence'].get('verified') else 'not verified'}): {s['licence']['evidence']}",
                      f"- **Quality and known biases:** {s['quality']}",
                      f"- **Use in GIL:** {s['gil_use']}",
                      f"- **Cite as:** {s['citation']}" + (f" https://doi.org/{s['doi']}" if s.get("doi") else "")]
            for e in s.get("evidence", []):
                lines.append(f"- **Checked {e['checked']}:** {e['url']} ({e['note']})")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
