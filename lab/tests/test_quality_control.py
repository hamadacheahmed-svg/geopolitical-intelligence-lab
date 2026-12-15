"""Phase 4: statistical tests, calibration, release gate, reproducibility comparison, launch retries."""

import subprocess
import sys

import numpy as np
import pytest

from geolab import gate, stat_tests
from geolab.engines import base
from geolab.reproduce import compare_results


def _panel(n_countries=60, months=60, seed=1):
    rng = np.random.default_rng(seed)
    risk = rng.beta(1, 6, n_countries)
    clusters = np.repeat(np.arange(n_countries), months)
    p_true = np.repeat(risk, months)
    y = (rng.random(len(p_true)) < p_true).astype(int)
    return p_true, y, clusters


def test_identical_forecasts_have_no_difference():
    p, y, c = _panel()
    t = stat_tests.paired_score_test(p, p, y, c)
    assert t["mean_difference"] == 0 and not t["a_better_significant"] and not t["b_better_significant"]


def test_true_probabilities_beat_climatology_significantly():
    p, y, c = _panel()
    t = stat_tests.paired_score_test(p, np.full_like(p, y.mean()), y, c)
    assert t["a_better_significant"] and t["mean_difference"] < 0 and t["ci95_bootstrap"][1] < 0


def test_clustered_se_exceeds_naive_se_when_errors_cluster():
    rng = np.random.default_rng(0)
    clusters = np.repeat(np.arange(30), 50)
    x = np.repeat(rng.normal(size=30), 50) + rng.normal(scale=0.1, size=1500)
    _, se_c = stat_tests.clustered_mean_se(x, clusters)
    assert se_c > 3 * x.std(ddof=1) / np.sqrt(len(x))


def test_calibration_detects_good_and_bad_forecasts():
    p, y, _ = _panel(200, 50)
    good = stat_tests.calibration(p, y)
    assert 0.8 < good["calibration_slope"] < 1.25 and abs(good["calibration_in_the_large"]) < 0.2
    assert good["spiegelhalter_p"] > 0.001
    bad = stat_tests.calibration(np.clip(p * 0.5, 0, 1), y)  # systematic under-forecasting
    assert bad["calibration_in_the_large"] > 0.3 and bad["spiegelhalter_p"] < 0.001


def test_gate_never_says_confirmed():
    sig = {"a_better_significant": True}
    good_cal = {"calibration_slope": 1.0, "calibration_in_the_large": 0.0, "ece": 0.01}
    assert gate.evaluate(sig, sig, good_cal)["label"] == "historically validated"
    assert gate.evaluate(sig, sig, good_cal, {"n": 150, "brier_skill_vs_climatology": 0.3})["label"] == "prospectively supported"
    assert gate.evaluate(sig, {"a_better_significant": False}, good_cal)["label"] == "provisional"
    labels = {"provisional", "historically validated", "prospectively supported"}
    assert "confirmed" not in " ".join(labels)


def test_reproduction_comparison():
    a = {"x": 1.0, "nested": {"y": [1, 2.0000000000001]}, "run_id": "r1", "created_at": "t"}
    b = {"x": 1.0, "nested": {"y": [1, 2.0]}, "run_id": "r2", "created_at": "u"}
    assert compare_results(a, b)["identical"]
    b["nested"]["y"][1] = 2.1
    r = compare_results(a, b)
    assert not r["identical"] and r["differences"][0]["key"] == "nested.y[1]"


def test_launch_is_retried_then_succeeds(monkeypatch, tmp_path):
    calls = {"n": 0}
    real = subprocess.run

    def flaky(*a, **kw):
        calls["n"] += 1
        if calls["n"] < 3:
            raise PermissionError("Access is denied")
        return real([sys.executable, "-c", "print('ok')"], **{k: v for k, v in kw.items() if k != "env"})

    monkeypatch.setattr(base, "RETRY_WAITS", (0, 0, 0))
    monkeypatch.setattr(base.subprocess, "run", flaky)
    r = base.run_process("test", ["x"], tmp_path, 30)
    assert calls["n"] == 3 and "ok" in r.stdout


def test_launch_gives_up_cleanly(monkeypatch, tmp_path):
    monkeypatch.setattr(base, "RETRY_WAITS", (0, 0))
    monkeypatch.setattr(base.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(PermissionError("denied")))
    with pytest.raises(base.EngineUnavailable):
        base.run_process("test", ["x"], tmp_path, 30)
