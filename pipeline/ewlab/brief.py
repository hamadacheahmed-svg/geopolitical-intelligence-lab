"""Draft GIL publications from the public snapshot. Drafts only: nothing here publishes.

    python -m ewlab brief weekly                    # weekly geopolitical intelligence briefing
    python -m ewlab brief monthly                   # monthly global risk assessment (one per data round)
    python -m ewlab brief performance               # monthly forecasting performance report
    python -m ewlab brief country --iso3 SDN        # country risk assessment scaffold
    python -m ewlab brief special --title "..." --iso3 SDN,SSD   # special report scaffold

Publication schedule (decided by GIL's editor, 17 December 2026; docs/gil/PUBLICATION_SCHEDULE.md):
weekly briefings, monthly global risk assessments, monthly forecasting performance reports,
country risk assessments when developments justify them, special reports for major crises.

Every draft holds only facts that can be read from GIL's own data, each labelled by kind
(verified, preliminary, machine-coded, model forecast). Every interpretation is left to an
analyst as an [ANALYST: ...] marker. The website build refuses to publish a file that still
contains one, so no report can go out with incomplete judgements. Files are written with
status: draft (visible only on preview builds) and are never overwritten.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import config
from .validation import build as build_validation

MARK = "[ANALYST:"
KINDS = ("weekly", "monthly", "performance", "country", "special")
TYPES = {"weekly": "Intelligence briefing", "monthly": "Global risk assessment",
         "performance": "Forecasting performance report", "country": "Country risk assessment",
         "special": "Special report"}
PREFIX = {"weekly": "WIB", "monthly": "GRA", "performance": "FPR", "country": "CRA", "special": "SR"}
MACHINE = ("Machine-coded by GDELT from news reports. Volumes follow media attention and coding errors are "
           "common; treat changes as prompts for checking, not as evidence of events.")
PRELIM = ("UCDP Candidate Events are coded from media reports and not yet verified by UCDP. They may be "
          "revised or removed in the final release.")


# ------------------------------------------------------------------ helpers
def _pct(p: float | None) -> str:
    if p is None:
        return "–"
    if p >= 0.995:
        return ">99%"
    if p < 0.005:
        return "<1%"
    return f"{round(p * 100)}%"


def _long_date(d: str | date) -> str:
    x = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{x.day} {x.strftime('%B %Y')}"


def _slugify(text: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", text.lower())).strip("-")[:60] or "report"


def table(header: list[str], rows: list[list]) -> list[str]:
    """A Markdown table padded the way the site's formatter (Prettier) writes it, so drafts pass its check."""
    cells = [[str(x) for x in header]] + [[str(x) for x in r] for r in rows]
    w = [max(3, *(len(r[i]) for r in cells)) for i in range(len(header))]
    line = lambda r: "| " + " | ".join(c.ljust(w[i]) for i, c in enumerate(r)) + " |"  # noqa: E731
    return [line(cells[0]), "| " + " | ".join("-" * x for x in w) + " |"] + [line(r) for r in cells[1:]]


class Snapshot:
    def __init__(self, d: Path, review_notes: Path | None = None):
        self.dir = d
        self.meta = json.loads((d / "meta.json").read_text())
        self.alerts = json.loads((d / "alerts.json").read_text())
        self.countries = {c["iso3"]: c for c in json.loads((d / "forecasts.json").read_text())["countries"]}
        mon = d / "monitoring.json"
        self.monitoring = json.loads(mon.read_text()) if mon.exists() else {}
        hist = d / "history.json"
        self.history = json.loads(hist.read_text()) if hist.exists() else {"months": [], "countries": {}}
        self.notes = []
        if review_notes and review_notes.exists():
            self.notes = [n for n in json.loads(review_notes.read_text()).get("notes", []) if n.get("status") == "under-review"]
        self.cutoff = self.meta["data_cutoff"]

    def name(self, iso3: str) -> str:
        return self.countries.get(iso3, {}).get("name", iso3)

    def f(self, iso3: str, h: int = 90) -> dict:
        return self.countries.get(iso3, {}).get("forecasts", {}).get(str(h), {})

    def level_alerts(self, level: str) -> list[dict]:
        rows = [a for a in self.alerts if a.get("kind") == "forecast_level" and a["level"] == level]
        return sorted(rows, key=lambda a: -(self.f(a["iso3"]).get("p") or 0))

    def onsets(self) -> list[dict]:
        return [a for a in self.alerts if a.get("kind") == "observed_onset"]

    def alert_isos(self) -> list[str]:
        return list(dict.fromkeys(a["iso3"] for a in self.onsets() + self.level_alerts("watch") + self.level_alerts("warning")))


def next_reference(pub_dir: Path, prefix: str, year: int) -> str:
    n = 0
    for f in pub_dir.glob("*.md"):
        m = re.search(rf"^reference:\s*GIL-{prefix}-{year}-(\d+)", f.read_text(), re.M)
        if m:
            n = max(n, int(m.group(1)))
    return f"GIL-{prefix}-{year}-{n + 1:03d}"


def previous_round(archive: Path, cutoff: str) -> list[dict] | None:
    files = sorted(f for f in archive.glob("alerts-*.json") if f.stem.removeprefix("alerts-") < cutoff)
    return json.loads(files[-1].read_text()) if files else None


def changes(cur: list[dict], prev: list[dict] | None) -> dict:
    lv = lambda rows: {a["iso3"]: a["level"] for a in rows if a.get("kind") == "forecast_level"}  # noqa: E731
    c = lv(cur)
    if prev is None:
        return {"first_round": True}
    p = lv(prev)
    return {
        "first_round": False,
        "new": sorted(i for i in c if i not in p),
        "ended": sorted(i for i in p if i not in c),
        "raised": sorted(i for i in c if i in p and p[i] == "watch" and c[i] == "warning"),
        "lowered": sorted(i for i in c if i in p and p[i] == "warning" and c[i] == "watch"),
    }


def gdelt_change(monitoring: dict, isos: list[str], days: int = 7) -> list[dict]:
    """Violent events coded by GDELT in the last `days` days against the `days` before, per country."""
    rows = monitoring.get("gdelt") or []
    if not rows:
        return []
    last = max(r["day"] for r in rows)
    end = date.fromisoformat(last)
    cut = (end - timedelta(days=days - 1)).isoformat()
    prev_cut = (end - timedelta(days=2 * days - 1)).isoformat()
    out = []
    for iso in isos:
        cur = sum(r["violent_events"] for r in rows if r["iso3"] == iso and r["day"] >= cut)
        prv = sum(r["violent_events"] for r in rows if r["iso3"] == iso and prev_cut <= r["day"] < cut)
        out.append({"iso3": iso, "last": cur, "previous": prv, "change": cur - prv, "window_end": last})
    return out


def front(kind: str, title: str, ref: str, today: date, countries: list[str], cutoff: str) -> list[str]:
    return ["---", f"title: {title}", f"type: {TYPES[kind]}", f"date: {today.isoformat()}", "status: draft",
            f"reference: {ref}",
            f"summary: Draft. {MARK} one or two sentences: the main judgement and how confident GIL is.]",
            f"countries: [{', '.join(dict.fromkeys(countries))}]",
            f"confidence: To be set. {MARK} overall confidence.]", f"data_cutoff: {cutoff}", "corrections: None.",
            "---", "",
            f"<!-- Draft generated by `python -m ewlab brief {kind}` from GIL's public snapshot. Facts and figures "
            "come from GIL's data: check them, then replace every ANALYST marker. The site will not publish this "
            "file while any marker remains. Label each statement as verified fact, preliminary or external "
            "reporting, model output, or GIL judgement. -->", ""]


def key_judgements() -> list[str]:
    return ["## Key judgements", "",
            f"1. {MARK} judgement, with likelihood and confidence, and the evidence behind it.]", ""]


def review_section(s: Snapshot, isos: list[str] | None = None) -> list[str]:
    notes = [n for n in s.notes if isos is None or n["iso3"] in isos]
    if not notes:
        return []
    return (["## Under editorial review", ""]
            + [f"- **{s.name(n['iso3'])}** (since {_long_date(n['added'])}): {n['note']}" for n in notes] + [""])


def limits_section(s: Snapshot) -> list[str]:
    val = build_validation(s.dir)["backtest"].get("models", {}).get("p_xgb")
    L = ["## Limits", ""]
    if val:
        w = val["alerts_onsets"]["watch"]
        L.append(f"- In its backtest the model reached the watch threshold for {w['hits']} of "
                 f"{w['hits'] + w['missed_events']} new conflicts (onsets after 12 quiet months). Most onsets are "
                 "not flagged in advance.")
    L += ["- The 180-day forecasts have a known fault and are not used in GIL publications.",
          "- The model covers state-based armed conflict only (UCDP). Protest, coups, terrorism without a state "
          "party, economic crises and elections are outside it.", ""]
    return L


def sources_section(s: Snapshot, gdelt: bool = False) -> list[str]:
    acc = _long_date(s.meta["generated_at"][:10])
    L = ["## Sources", "",
         f"- Uppsala Conflict Data Program (2026) UCDP Georeferenced Event Dataset and Candidate Events. "
         f"Available at: https://ucdp.uu.se/downloads/ (Accessed: {acc}).",
         f"- Geopolitical Intelligence Lab (2026) Forecasts, model {s.meta['model_version']}, data cutoff "
         f"{_long_date(s.cutoff)}. Available at: /early-warning."]
    if gdelt:
        L.append(f"- The GDELT Project (2026) GDELT 1.0 daily event files. Available at: "
                 f"http://data.gdeltproject.org/events/ (Accessed: {acc}).")
    return L + [f"- {MARK} any further sources, Harvard style.]", ""]


def forecast_line(s: Snapshot, iso: str) -> str:
    f = s.f(iso)
    return f"{s.name(iso)}: {_pct(f.get('p'))} (80% interval {_pct(f.get('p10'))} to {_pct(f.get('p90'))})"


# ------------------------------------------------------------------ kinds
def monthly(s: Snapshot, pub_dir: Path, today: date) -> tuple[str, str]:
    lc = _long_date(s.cutoff)
    warning, watch, onsets = s.level_alerts("warning"), s.level_alerts("watch"), s.onsets()
    ch = changes(s.alerts, previous_round(s.dir / "archive", s.cutoff))
    L = front("monthly", f"Global risk assessment, data to {lc}", next_reference(pub_dir, "GRA", today.year), today,
              [a["iso3"] for a in onsets + watch], s.cutoff)
    L += key_judgements() + ["## What changed this round", ""]
    if ch["first_round"]:
        L.append("This is the first round in GIL's permanent alert archive, so there is no earlier round to compare with.")
    else:
        for k, label in (("new", "New alerts"), ("raised", "Raised from watch to warning"),
                         ("lowered", "Lowered from warning to watch"), ("ended", "Alerts that ended")):
            L.append(f"- **{label}:** {', '.join(s.name(i) for i in ch[k]) or 'none'}.")
    L += ["", "## Observed events (preliminary)", "", PRELIM, ""]
    L += [f"- {a['message']}" for a in onsets] or ["- No new onsets were recorded in the last month of data."]
    L += ["", "## Model forecasts", "",
          f"Model {s.meta['model_version']} (provisional). Probability that UCDP records at least one state-based "
          f"armed-conflict event within 90 days of {lc}. Intervals are the 10th to 90th percentile of the model's "
          "bootstrap and show estimation uncertainty only.", "",
          f"**Watch ({int(config.ALERT_THRESHOLDS['watch'] * 100)}% to {int(config.ALERT_THRESHOLDS['warning'] * 100)}%):**", ""]
    L += [f"- {forecast_line(s, a['iso3'])}" for a in watch] or ["- None."]
    ongoing = sum(1 for a in warning if (s.countries[a["iso3"]].get("indicators", {}).get("sb_any_12") or 0) >= 1)
    L += ["", f"**Warning (60% or more):** {len(warning)} countries, {ongoing} of them with at least one "
          "state-based event in the 12 months to the cutoff: " + ", ".join(s.name(a["iso3"]) for a in warning) + ".", ""]
    L += review_section(s)
    L += ["## Other risk categories", "",
          f"{MARK} developments in political violence, regime instability, economic disruption and elections that "
          "GIL's data do not yet cover. Attribute every statement to its source.]", "",
          "## GIL assessment", "", f"{MARK} analysis of the countries that matter most this round, alternative "
          "explanations, and what would change the judgement.]", ""]
    L += limits_section(s) + ["## Indicators to watch", "", f"{MARK} what would signal escalation or de-escalation.]", ""]
    L += sources_section(s)
    return f"gil-gra-{s.cutoff[:7]}-global-risk-assessment", "\n".join(L)


def weekly(s: Snapshot, pub_dir: Path, today: date) -> tuple[str, str]:
    y, w, _ = today.isocalendar()
    ref = f"GIL-{PREFIX['weekly']}-{y}-W{w:02d}"
    isos = s.alert_isos()
    gd = sorted(gdelt_change(s.monitoring, isos), key=lambda r: -r["change"])
    L = front("weekly", f"Weekly intelligence briefing, week {w} of {y}", ref, today, isos[:12], s.cutoff)
    L += key_judgements() + ["## This week in GIL's data", "",
                             f"- Latest conflict data: UCDP to {_long_date(s.cutoff)}; forecasts from the run of "
                             f"{_long_date(s.meta['generated_at'][:10])} (model {s.meta['model_version']}, provisional).",
                             f"- Current alerts: {len(s.level_alerts('warning'))} warning, {len(s.level_alerts('watch'))} "
                             f"watch, {len(s.onsets())} observed onsets (details in the monthly global risk assessment).", ""]
    if gd:
        end = gd[0]["window_end"]
        L += [f"## News-coded violence, 7 days to {_long_date(end)} (machine-coded)", "", MACHINE, ""]
        L += table(["Country", "Violent events coded, last 7 days", "Previous 7 days", "Change"],
                   [[s.name(r["iso3"]), r["last"], r["previous"], f"{r['change']:+d}"] for r in gd[:10]])
        L.append("")
    news = [n for n in (s.monitoring.get("news") or []) if n.get("iso3") in isos]
    if news:
        L += ["## Reports to check (unverified links)", "", "Collected automatically; not read or checked by GIL.", ""]
        L += [f"- {s.name(n['iso3'])}: [{n['title']}]({n['url']}) ({n.get('domain') or 'source'})" for n in news[:15]]
        L.append("")
    L += ["## Key developments", "", f"{MARK} the week's significant developments across the five risk categories, "
          "each attributed to its source and labelled as verified fact or reporting.]", ""]
    L += review_section(s)
    L += ["## GIL assessment", "", f"{MARK} what the developments mean, and how confident GIL is.]", "",
          "## Week ahead", "", f"{MARK} scheduled events (elections, summits, deadlines) and what to watch.]", ""]
    L += sources_section(s, gdelt=bool(gd))
    return f"gil-wib-{y}-w{w:02d}-weekly-briefing", "\n".join(L)


def performance(s: Snapshot, pub_dir: Path, today: date) -> tuple[str, str]:
    rep = build_validation(s.dir)
    m = rep["backtest"].get("models", {})
    gm, hist = m.get("p_xgb"), m.get("p_history")
    ref = f"GIL-{PREFIX['performance']}-{today.year}-{today.month:02d}"
    L = front("performance", f"Forecasting performance report, {today.strftime('%B %Y')}", ref, today, [], s.cutoff)
    L += key_judgements() + ["## Live forecasts", ""]
    live = rep["live"]
    if live.get("status") == "scored":
        L += table(["Horizon (days)", "Scored forecasts", "Brier", "Watch alerts", "False alarms", "Missed events"],
                   [[h, r["n"], r["brier"], r["alerts"]["watch"]["alerts"], r["alerts"]["watch"]["false_alarms"],
                     r["alerts"]["watch"]["missed_events"]]
                    for h, r in sorted(live["by_horizon"].items(), key=lambda x: int(x[0]))])
    else:
        L.append(f"{live.get('message')} The first 90-day windows close on 31 January 2027; they are scored once "
                 "UCDP publishes data for the whole window.")
    L += ["", "## Out-of-sample backtest (90-day horizon)", ""]
    if gm and hist:
        yrs = rep["backtest"]["test_years"]
        dash = lambda v: "–" if v is None else v  # noqa: E731
        L += [f"{rep['method']} Test years {yrs[0]} to {yrs[-1]}.", ""]
        L += table(["", "Brier", "Brier, onsets only"],
                   [["GIL model", gm["all"]["brier"], gm["onsets"]["brier"]],
                    ["Conflict-history baseline", hist["all"]["brier"], hist["onsets"]["brier"]]])
        L.append("")
        L += table(["Threshold", "Cases", "Alerts", "False alarms", "Missed events", "Precision", "Recall"],
                   [[f"{lvl} ({int(t['threshold'] * 100)}%)", subset, t["alerts"], t["false_alarms"], t["missed_events"],
                     dash(t["precision"]), dash(t["recall"])]
                    for subset, key in (("all", "alerts"), ("onsets", "alerts_onsets")) for lvl, t in gm[key].items()])
        bad = [c for c in gm["all"]["calibration"] if not c["within_interval"]]
        L += ["", "**Calibration.** " + (
            "In these forecast bands the observed rate lies outside its 95% interval: "
            + "; ".join(f"{c['bin_low']:.0%}–{c['bin_high']:.0%} (forecast {c['mean_predicted']:.1%}, observed "
                        f"{c['observed_rate']:.1%})" for c in bad) + "." if bad else "Every forecast band is within its 95% interval.")]
    else:
        L.append("No backtest file was found.")
    L += ["", "## GIL assessment", "", f"{MARK} what the record shows, whether anything changed since last month, and "
          "what GIL will do about it.]", ""]
    L += sources_section(s)
    return f"gil-fpr-{today.year}-{today.month:02d}-forecasting-performance", "\n".join(L)


def country(s: Snapshot, pub_dir: Path, today: date, iso3: str) -> tuple[str, str]:
    iso3 = iso3.upper()
    if iso3 not in s.countries:
        raise ValueError(f"Unknown country code {iso3}")
    c, nm = s.countries[iso3], s.name(iso3)
    ind = c.get("indicators", {})
    hist = s.history["countries"].get(iso3)
    L = front("country", f"{nm}: country risk assessment", next_reference(pub_dir, "CRA", today.year), today, [iso3], s.cutoff)
    L += key_judgements() + ["## What GIL's data show", ""]
    L.append(f"- **Recorded violence (UCDP, final and preliminary):** {int(ind.get('sb_events_12_raw') or 0)} state-based "
             f"events and {int(ind.get('sb_fat_12_raw') or 0)} best-estimate deaths in the 12 months to {_long_date(s.cutoff)}.")
    if hist:
        months = s.history["months"][-6:]
        L.append("- **Last six months (state-based events):** " + ", ".join(
            f"{m}: {n}" for m, n in zip(months, hist["sb_n"][-6:])) + ".")
    for h in (30, 90):
        f = s.f(iso3, h)
        L.append(f"- **Model forecast, {h} days (provisional):** {_pct(f.get('p'))} (80% interval {_pct(f.get('p10'))} "
                 f"to {_pct(f.get('p90'))}).")
    lvl = next((a["level"] for a in s.alerts if a["iso3"] == iso3 and a.get("kind") == "forecast_level"), None)
    L.append(f"- **Alert level:** {lvl or 'below threshold'}.")
    gd = gdelt_change(s.monitoring, [iso3])
    if gd:
        r = gd[0]
        L.append(f"- **News-coded violence (GDELT, machine-coded):** {r['last']} events in the 7 days to "
                 f"{_long_date(r['window_end'])}, against {r['previous']} in the 7 days before.")
    L.append("")
    L += review_section(s, [iso3])
    L += ["## Background", "", f"{MARK} the conflict actors, their aims and capabilities, with sources.]", "",
          "## Risk by category", "", f"{MARK} armed conflict, political violence, regime instability, economic "
          "disruption, elections and backsliding: what is known for each, and what is not.]", "",
          "## Scenarios", "", f"{MARK} two or three scenarios with rough likelihoods and their signposts.]", "",
          "## GIL assessment", "", f"{MARK} judgement, alternative explanations, what would change it.]", ""]
    L += limits_section(s) + sources_section(s, gdelt=bool(gd))
    return f"gil-cra-{today.isoformat()}-{iso3.lower()}", "\n".join(L)


def special(s: Snapshot, pub_dir: Path, today: date, title: str, isos: list[str]) -> tuple[str, str]:
    isos = [i.strip().upper() for i in isos if i.strip()]
    unknown = [i for i in isos if i not in s.countries]
    if unknown:
        raise ValueError(f"Unknown country codes: {', '.join(unknown)}")
    L = front("special", title, next_reference(pub_dir, "SR", today.year), today, isos, s.cutoff)
    L += key_judgements() + ["## What happened", "", f"{MARK} the crisis in brief: verified facts first, each with "
                             "its source and time; then reporting, attributed.]", "", "## GIL's data on the countries involved", ""]
    for iso in isos:
        ind = s.countries[iso].get("indicators", {})
        f = s.f(iso)
        L.append(f"- **{s.name(iso)}:** {int(ind.get('sb_events_12_raw') or 0)} state-based events in the 12 months to "
                 f"{_long_date(s.cutoff)} (UCDP); 90-day forecast {_pct(f.get('p'))} (80% interval "
                 f"{_pct(f.get('p10'))} to {_pct(f.get('p90'))}).")
    L += ["", "GIL's data end on the cutoff date above, so they may predate the crisis.", ""]
    L += review_section(s, isos)
    L += ["## GIL assessment", "", f"{MARK} what it means, how it could develop, how confident GIL is.]", "",
          "## Indicators to watch", "", f"{MARK} signposts for escalation and de-escalation.]", ""]
    L += limits_section(s) + sources_section(s)
    return f"gil-sr-{today.isoformat()}-{_slugify(title)}", "\n".join(L)


def draft(kind: str, snapshot: Path, pub_dir: Path, review_notes: Path | None = None, today: date | None = None,
          iso3: str = "", title: str = "") -> tuple[str, str]:
    today = today or datetime.now(timezone.utc).date()
    s = Snapshot(snapshot, review_notes)
    if kind == "weekly":
        return weekly(s, pub_dir, today)
    if kind == "monthly":
        return monthly(s, pub_dir, today)
    if kind == "performance":
        return performance(s, pub_dir, today)
    if kind == "country":
        if not iso3:
            raise ValueError("A country risk assessment needs --iso3.")
        return country(s, pub_dir, today, iso3)
    if kind == "special":
        if not title or not iso3:
            raise ValueError("A special report needs --title and --iso3.")
        return special(s, pub_dir, today, title, iso3.split(","))
    raise ValueError(f"kind must be one of {KINDS}")


def write(kind: str, snapshot: Path, pub_dir: Path, review_notes: Path | None = None, today: date | None = None,
          **kw) -> Path | None:
    """Write the draft; return None (and write nothing) if a report for this period already exists.
    An existing file, draft or published, is never overwritten."""
    slug, text = draft(kind, snapshot, pub_dir, review_notes, today, **kw)
    path = pub_dir / f"{slug}.md"
    if path.exists():
        return None
    path.write_text(text)
    return path
