"""Command line for the historical lab.

    python -m ewlab.history inventory [--markdown FILE]   # validate sources.json (and render it)
    python -m ewlab.history licences --use commercial     # licence decision for every source
    python -m ewlab.history cite-check [--json FILE]      # check every DOI against Crossref
    python -m ewlab.history probe OUT.json                # reach sources, profile open files (Actions)
    python -m ewlab.history hx001 OUT_DIR                 # run experiment HX001 (Actions)
    python -m ewlab.history hx002 OUT_DIR                 # run experiment HX002 (Actions)
    python -m ewlab.history hx003-inputs OUT_DIR          # describe HX003 inputs, no model (Actions)
    python -m ewlab.history hx003 OUT_DIR                 # run experiment HX003 (Actions)
    python -m ewlab.history hx003-prospective OUT_DIR     # frozen HX003 forecasts for 2026-2030 (Actions)
    python -m ewlab.history hx004 OUT_DIR                 # run experiment HX004, coups (Actions)
    python -m ewlab.history hx005 OUT_DIR                 # run experiment HX005, recalibration (Actions)
"""

from __future__ import annotations

import argparse
import json
import sys
import time

from . import inventory, licence


def cite_check(out: str | None) -> int:
    import requests

    from .. import config

    res, bad = [], 0
    for s in inventory.load():
        if not s.get("doi"):
            continue
        rec = {"id": s["id"], "doi": s["doi"]}
        for attempt in range(4):
            r = requests.get(f"https://api.crossref.org/works/{s['doi']}", timeout=30,
                             headers={"User-Agent": config.USER_AGENT})
            if r.status_code != 429:
                break
            time.sleep(5 * (attempt + 1))
        if r.status_code == 200:
            m = r.json()["message"]
            rec.update(status="found", title=(m.get("title") or [""])[0],
                       year=(m.get("issued", {}).get("date-parts") or [[None]])[0][0],
                       container=(m.get("container-title") or [""])[0])
            words = [w for w in rec["title"].lower().replace("-", " ").split() if len(w) > 4][:3]
            rec["title_in_citation"] = all(w.strip(":,.'") in s["citation"].lower().replace("-", " ") for w in words)
            bad += not rec["title_in_citation"]
        else:
            rec["status"] = f"HTTP {r.status_code} (DataCite DOIs are not in Crossref)"
        res.append(rec)
        print(f"{rec['id']:28s} {rec['status']:10s} {rec.get('year', '')} {rec.get('title', '')[:70]}")
        time.sleep(1)
    if out:
        with open(out, "w") as f:
            json.dump(res, f, indent=1)
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ewlab.history")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("inventory")
    a.add_argument("--markdown")
    b = sub.add_parser("licences")
    b.add_argument("--use", choices=licence.USES, default="publish_derived")
    c = sub.add_parser("cite-check")
    c.add_argument("--json")
    d = sub.add_parser("probe")
    d.add_argument("out")
    d.add_argument("--only", nargs="*")
    e = sub.add_parser("hx001")
    e.add_argument("out")
    f = sub.add_parser("hx002")
    f.add_argument("out")
    g = sub.add_parser("hx003-inputs")
    g.add_argument("out")
    h = sub.add_parser("hx003")
    h.add_argument("out")
    i = sub.add_parser("hx003-prospective")
    i.add_argument("out")
    j = sub.add_parser("hx004")
    j.add_argument("out")
    j5 = sub.add_parser("hx005")
    j5.add_argument("out")
    args = ap.parse_args(argv)

    if args.cmd == "inventory":
        src = inventory.load()
        probs = inventory.problems(src)
        for p in probs:
            print("PROBLEM:", p)
        print(f"{len(src)} sources, {len(probs)} problems")
        if args.markdown:
            with open(args.markdown, "w", encoding="utf-8") as f:
                f.write(inventory.to_markdown(src))
        return 1 if probs else 0
    if args.cmd == "licences":
        for d_ in licence.audit(inventory.load(), args.use):
            print(f"{d_.source:28s} {d_.decision:24s} {d_.note}")
        return 0
    if args.cmd == "cite-check":
        return cite_check(args.json)
    if args.cmd == "probe":
        from . import probe
        return probe.run(args.out, args.only)
    if args.cmd == "hx001":
        from . import hx001
        return hx001.main(args.out)
    if args.cmd == "hx002":
        from . import hx002
        return hx002.main(args.out)
    if args.cmd == "hx003-inputs":
        from . import hx003
        return hx003.inputs(args.out)
    if args.cmd == "hx003":
        from . import hx003
        return hx003.main(args.out)
    if args.cmd == "hx003-prospective":
        from . import hx003
        return hx003.prospective(args.out)
    if args.cmd == "hx004":
        from . import hx004
        return hx004.main(args.out)
    if args.cmd == "hx005":
        from . import hx005
        return hx005.main(args.out)
    return 2


if __name__ == "__main__":
    sys.exit(main())
