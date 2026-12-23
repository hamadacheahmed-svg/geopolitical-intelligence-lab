"""`python -m ewlab.risk inspect`: print the structure of candidate sources (lab only), so parsers are
written against the real files. Prints samples and counts; never writes anything."""

from __future__ import annotations

import io
import json
import xml.etree.ElementTree as ET
from collections import Counter

import pandas as pd

from ..http import session

POWELL = "https://jonathanmpowell.com/wp-content/uploads/2026/04/{}.xlsx"


def _get(url, **kw):
    r = session().get(url, timeout=120, **kw)
    print(f"\n=== {url} -> HTTP {r.status_code}, {len(r.content)} bytes, {r.headers.get('Last-Modified')}")
    return r


def main() -> int:
    for name in ("electionlist", "leaderlist", "regimelist"):
        try:
            r = _get(POWELL.format(name))
            x = pd.read_excel(io.BytesIO(r.content), sheet_name=None)
            for sh, df in x.items():
                print(f"sheet {sh}: shape {df.shape}; columns {list(df.columns)[:40]}")
                print(df.head(5).to_string()[:2500])
                print(df.tail(3).to_string()[:1500])
        except Exception as e:
            print("ERR", type(e).__name__, e)
    try:
        r = _get("https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.CSV")
        df = pd.read_csv(io.BytesIO(r.content), header=None, encoding="latin-1", on_bad_lines="skip")
        print(df.shape, df.head(3).to_string()[:1500])
        progs = Counter()
        for v in df[3].astype(str):
            for p in v.replace("]", "").split("["):
                p = p.strip()
                if p:
                    progs[p] += 1
        print("programs:", progs.most_common(120))
    except Exception as e:
        print("ERR", type(e).__name__, e)
    try:
        r = _get("https://scsanctions.un.org/resources/xml/en/consolidated.xml")
        root = ET.fromstring(r.content)
        print("root", root.tag, root.attrib)
        lists = Counter(e.text for e in root.iter("UN_LIST_TYPE"))
        print("UN_LIST_TYPE:", lists.most_common())
        first = next(root.iter("INDIVIDUAL"))
        print(ET.tostring(first)[:1500])
    except Exception as e:
        print("ERR", type(e).__name__, e)
    try:
        r = _get("https://data.europa.eu/api/hub/search/datasets/consolidated-list-of-persons-groups-and-entities-subject-to-eu-financial-sanctions")
        d = r.json()["result"]
        for dist in d.get("distributions", []):
            print(dist.get("format", {}).get("id"), dist.get("access_url"), dist.get("download_url"),
                  (dist.get("title") or {}).get("en"))
        print("licence:", json.dumps(d.get("license") or [dist.get("license") for dist in d.get("distributions", [])][:2])[:500])
    except Exception as e:
        print("ERR", type(e).__name__, e)
    for page in ("2026 national electoral calendar", "2027 national electoral calendar"):
        try:
            r = _get("https://en.wikipedia.org/w/api.php", params={"action": "parse", "page": page, "prop": "wikitext",
                                                                  "format": "json", "formatversion": 2})
            w = r.json()["parse"]["wikitext"]
            print(len(w), w[:3500])
        except Exception as e:
            print("ERR", type(e).__name__, e)
    for slug in ("political-regime-ert", "free-and-fair-elections-index"):
        try:
            r = _get(f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true")
            df = pd.read_csv(io.BytesIO(r.content))
            print(df.shape, list(df.columns), df.tail(3).to_string())
            for c in df.columns[3:4]:
                print(df[c].value_counts().head(20))
        except Exception as e:
            print("ERR", type(e).__name__, e)
    for url in ("https://www.electionguide.org/robots.txt", "https://www.idea.int/robots.txt",
                "https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/AJGVIT"):
        try:
            r = _get(url)
            print(r.text[:800])
        except Exception as e:
            print("ERR", type(e).__name__, e)
    return 0
