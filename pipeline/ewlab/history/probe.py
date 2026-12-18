"""Coverage probe: reach each inventory source from GitHub Actions and record what is there.

For every source with a landing page the probe records the HTTP status and the data-file links
on the page. It downloads and profiles files **only** where the licence class allows it without
accepting new terms on Med's behalf:

* downloaded: open licences (CC BY, CC BY-SA) and pages that state no terms at all;
* page check only: sources whose terms say "by downloading you agree" (Correlates of War), that
  forbid redistribution (Center for Systemic Peace, GSDB, GTD), that need a form or an account,
  or whose licence has terms that have not been read yet.

Nothing is stored in the repository or the database. Results go to a JSON file and the job log.
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd

from .. import config
from ..http import download, session
from . import inventory, profile, provenance

DATA_EXT = (".csv", ".xlsx", ".xls", ".zip", ".dta", ".tab", ".dat", ".txt")
MAX_BYTES = 80 * 1024 * 1024
MAX_FILES_PER_SOURCE = 3

# source id -> (landing page, may download?, reason)
PROBES = {
    "ucdp-prio-acd": ("https://ucdp.uu.se/downloads/", True, "CC BY 4.0"),
    "icb": ("https://sites.duke.edu/icbdata/data-collections/", True, "no terms stated; citation requested"),
    "cline-coups": ("https://databank.illinois.edu/datasets/IDB-8049473", True, "CC BY"),
    "archigos": ("https://rochester.edu/college/faculty/hgoemans/data.htm", True, "no terms stated; citation requested"),
    "powell-thyne": ("https://jonathanmpowell.com/coups/", True, "already used by the Phase 3 lab"),
    "maddison": ("https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023?lang=en", True, "CC BY 4.0"),
    "wb-inflation": ("https://www.worldbank.org/en/research/brief/inflation-database", True, "World Bank page, citation requested"),
    "reinhart-rogoff": ("https://rogoff.scholars.harvard.edu/time-different%E2%80%94data-files", True, "no terms stated"),
    "gw-statelist": ("http://ksgleditsch.com/data-4.html", True, "academic reference list"),
    "vdem": ("https://v-dem.net/data/the-v-dem-dataset/", False, "official file sits behind a form; GIL uses the OWID copy"),
    "cow-war": ("https://correlatesofwar.org/data-sets/", False, "downloading means accepting COW terms: needs Med's decision"),
    "csp-inscr": ("https://systemicpeace.org/inscrdata.html", False, "no redistribution without written permission"),
    "gsdb": ("https://globalsanctionsdatabase.com/", False, "request form; no commercial use"),
    "gtd": ("https://start.umd.edu/gtd-terms", False, "registration and non-commercial licence"),
    "jst-macrohistory": ("https://www.nber.org/research/data/jorda-schularick-taylor-macrohistory", False, "licence terms not read yet"),
    "boc-boe-defaults": ("https://www.bankofcanada.ca/2026/10/staff-analytical-paper-2026-48/", False, "terms of use not read yet"),
    "laeven-valencia": ("https://www.imf.org/en/publications/wp/issues/2018/09/14/systemic-banking-crises-revisited-46232", False, "IMF terms not read; hosts refused GitHub before"),
    "navco": ("https://dataverse.harvard.edu/dataverse/navco", False, "Dataverse terms to check"),
    "energy-institute": ("https://www.energyinst.org/statistical-review", False, "terms not read yet"),
}


def links(html: str, base: str) -> list[str]:
    hrefs = re.findall(r"""href\s*=\s*["']([^"'#]+)["']""", html, flags=re.I)
    out = []
    for h in hrefs:
        u = urljoin(base, h.strip())
        path = u.split("?", 1)[0].lower()
        if path.endswith(DATA_EXT) or re.search(r"/(datafiles?|bitstreams?|api/access/datafile)/", path):
            if u not in out:
                out.append(u)
    return out


def read_any(path: Path, name: str) -> list[tuple[str, pd.DataFrame]]:
    """Read csv/xlsx/dta (also inside a zip). Returns (member name, frame) pairs."""
    low = name.lower()
    if low.endswith(".zip"):
        res = []
        with zipfile.ZipFile(path) as z:
            for m in z.namelist()[:10]:
                if m.lower().endswith((".csv", ".xlsx", ".xls", ".dta", ".tab")):
                    tmp = path.parent / ("_m_" + Path(m).name)
                    tmp.write_bytes(z.read(m))
                    res += read_any(tmp, m)
        return res
    if low.endswith((".csv", ".tab", ".txt", ".dat")):
        return [(name, pd.read_csv(path, sep=None, engine="python", encoding_errors="replace", nrows=500_000))]
    if low.endswith((".xlsx", ".xls")):
        sheets = pd.read_excel(path, sheet_name=None)
        return [(f"{name}:{k}", v) for k, v in list(sheets.items())[:6]]
    if low.endswith(".dta"):
        return [(name, pd.read_stata(path, convert_categoricals=False))]
    return []


def probe_source(sid: str, src: dict, manifest: Path | None = None) -> dict:
    page, may_download, why = PROBES[sid]
    rec = {"id": sid, "landing": page, "download_allowed": may_download, "reason": why}
    try:
        r = session().get(page, timeout=config.HTTP_TIMEOUT)
        rec["status"] = r.status_code
        found = links(r.text, r.url) if r.ok else []
        rec["data_links"] = found[:25]
    except Exception as e:  # network error
        rec["status"] = f"error: {type(e).__name__}"
        return rec
    if sid == "ucdp-prio-acd":
        found = ["https://ucdp.uu.se/downloads/ucdpprio/ucdp-prio-acd-261-csv.zip"] + found
    if sid == "gw-statelist":
        found = ["http://ksgleditsch.com/data/iisystem.dat"] + [u for u in found if not u.endswith("iisystem.dat")]
    if not may_download:
        return rec
    files = []
    for url in found[:MAX_FILES_PER_SOURCE]:
        f = {"url": url}
        try:
            head = session().head(url, timeout=60, allow_redirects=True)
            size = int(head.headers.get("Content-Length") or 0)
            if size > MAX_BYTES:
                f["skipped"] = f"{size} bytes, over the probe limit"
                files.append(f)
                continue
            name = re.sub(r"[^A-Za-z0-9._-]", "_", url.rsplit("/", 1)[-1])[:80] or "file"
            cd = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', head.headers.get("Content-Disposition", ""))
            if cd and not name.lower().endswith(DATA_EXT):
                name = re.sub(r"[^A-Za-z0-9._-]", "_", cd.group(1))[:80]
            d = download(url, f"probe_{sid}_{name}", max_age_hours=24)
            f.update(sha256=d.sha256, bytes=d.bytes, last_modified=d.last_modified)
            if manifest:
                provenance.append(manifest, provenance.Record(sid, url, d.sha256, d.bytes,
                                                              last_modified=d.last_modified,
                                                              licence=src["licence"]["name"],
                                                              parser="ewlab.history.probe.read_any",
                                                              notes="coverage probe"))
            tables = []
            for member, df in read_any(d.path, name):
                p = profile.profile(df)
                p["member"] = member
                p["differences_from_stated"] = profile.compare(src["coverage"], p)
                tables.append(p)
            f["tables"] = tables
        except Exception as e:  # keep going: one bad file must not stop the probe
            f["error"] = f"{type(e).__name__}: {str(e)[:200]}"
        files.append(f)
    rec["files"] = files
    return rec


def run(out_file: str, only: list[str] | None = None) -> int:
    sources = {s["id"]: s for s in inventory.load()}
    out = Path(out_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    manifest = out.with_name("probe-provenance.jsonl")
    results = []
    for sid in PROBES:
        if only and sid not in only:
            continue
        print(f"probing {sid} ...", flush=True)
        results.append(probe_source(sid, sources[sid], manifest))
    out.write_text(json.dumps(results, indent=1, default=str))
    print("=====PROBE RESULTS JSON BEGIN=====")
    print(json.dumps(results, indent=1, default=str))
    print("=====PROBE RESULTS JSON END=====")
    return 0
