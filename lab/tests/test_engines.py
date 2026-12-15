"""Integration tests: each engine is tested on its own (run with: python -m pytest --engines).

A test skips, rather than fails, when its application is not installed, not licensed or not
running, so one missing app never blocks the others.
"""

from pathlib import Path

import httpx
import pandas as pd
import pytest

from geolab.config import LAB_DIR, load_config
from geolab.engines.arcgis import ArcGISEngine
from geolab.engines.base import EngineUnavailable
from geolab.engines.neo4j_http import Neo4jHTTP
from geolab.engines.rscript import REngine
from geolab.engines.spss import SPSSEngine
from geolab.engines.stata import StataEngine
from geolab.experiments.exp001_cross_engine_logit import fit_python, parse_spss_oxml

CFG = load_config()
SCRIPTS = LAB_DIR / "scripts"


@pytest.fixture(scope="module")
def small_panel(tmp_path_factory):
    import numpy as np

    rng = np.random.default_rng(42)
    n = 3000
    df = pd.DataFrame({"iso3": "AAA", "month": "2020-01", "year": 2020, "sb_n": 0,
                       "log_sb_1": rng.exponential(0.5, n), "log_sb_3": rng.exponential(0.8, n),
                       "any_sb_12": rng.integers(0, 2, n).astype(float)})
    eta = -2 + 0.6 * df.log_sb_1 + 1.1 * df.log_sb_3 + 1.5 * df.any_sb_12
    df["y_next"] = (rng.random(n) < 1 / (1 + np.exp(-eta))).astype(int)
    return df


def _skip_if_unavailable(fn):
    try:
        return fn()
    except EngineUnavailable as exc:
        pytest.skip(str(exc))


def _folder(tmp_path, panel):
    panel.to_csv(tmp_path / "panel.csv", index=False, float_format="%.15g")
    return tmp_path


def _close(a: pd.DataFrame, b: pd.DataFrame, tol=1e-4):
    a, b = a.set_index("term"), b.set_index("term")
    for t in a.index:
        assert abs(a.at[t, "estimate"] - b.at[t, "estimate"]) < tol, t


@pytest.mark.engine
def test_r(small_panel, tmp_path):
    eng = _skip_if_unavailable(lambda: REngine(CFG.engine("r")))
    eng.run_script(SCRIPTS / "r" / "logit_xeng.R", _folder(tmp_path, small_panel), ["panel.csv", "out.csv"])
    _close(fit_python(small_panel), pd.read_csv(tmp_path / "out.csv"))


@pytest.mark.engine
def test_stata(small_panel, tmp_path):
    eng = _skip_if_unavailable(lambda: StataEngine(CFG.engine("stata")))
    eng.run_do(SCRIPTS / "stata" / "logit_xeng.do", _folder(tmp_path, small_panel))
    _close(fit_python(small_panel), pd.read_csv(tmp_path / "coef_stata.csv"))


@pytest.mark.engine
def test_spss(small_panel, tmp_path):
    eng = _skip_if_unavailable(lambda: SPSSEngine(CFG.engine("spss")))
    eng.run_syntax((SCRIPTS / "spss" / "logit_xeng.sps").read_text(encoding="utf-8"), _folder(tmp_path, small_panel))
    _close(fit_python(small_panel), parse_spss_oxml(tmp_path / "coef_spss.xml"))


@pytest.mark.engine
def test_arcgis_licence(tmp_path):
    eng = _skip_if_unavailable(lambda: ArcGISEngine(CFG.engine("arcgis")))
    info = eng.licence(tmp_path)
    assert info["product"] in ("ArcInfo", "ArcEditor", "ArcView")


@pytest.mark.engine
def test_neo4j_roundtrip():
    def make():
        neo = Neo4jHTTP(CFG.engine("neo4j"), CFG.secret("NEO4J_PASSWORD"))
        neo.ping()
        return neo
    neo = _skip_if_unavailable(make)
    assert neo.query("RETURN 1 AS one") == [{"one": 1}]


def test_neo4j_query_parsing_without_server(monkeypatch):
    def handler(request):
        assert request.url.path == "/db/neo4j/query/v2"
        return httpx.Response(202, json={"data": {"fields": ["one"], "values": [[1]]}})

    neo = Neo4jHTTP({"url": "http://localhost:7474"}, "pw")
    neo.client = httpx.Client(base_url="http://localhost:7474", transport=httpx.MockTransport(handler))
    assert neo.query("RETURN 1 AS one") == [{"one": 1}]
