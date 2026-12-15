"""Release gate: what may be said about a forecasting model (Phase 4).

Labels, from weakest to strongest. There is deliberately no 'confirmed' label: a probability
forecast can be well validated, but it never becomes a confirmed prediction.

* provisional                       - fails at least one historical criterion
* historically validated            - passes every historical criterion; live record too short
* prospectively supported           - also passes on resolved live forecasts

Thresholds are the lab's own, written down in advance so that they cannot be tuned after
seeing results. Change them only with a dated note in the documentation.

Change log:
- 2026-12-15  Criteria set (Phase 4). Med reviewed the first results and decided to keep the
              strict calibration-in-the-large criterion (docs/integration/PHASE_4_QUALITY_CONTROL.md, s.3).
"""

from __future__ import annotations

CRITERIA = {
    "skill_vs_climatology_significant": "Brier better than climatology, country-bootstrap 95% CI excludes 0",
    "skill_vs_naive_significant": "Brier better than the naive conflict-history benchmark, 95% CI excludes 0",
    "calibration_slope_ok": "Recalibration slope between 0.8 and 1.25",
    "calibration_in_the_large_ok": "Calibration-in-the-large between -0.2 and 0.2 (log-odds)",
    "ece_ok": "Expected calibration error at most 0.02",
}
MIN_LIVE_RESOLVED = 100


def evaluate(vs_climatology: dict, vs_naive: dict | None, calib: dict, live: dict | None = None) -> dict:
    checks = {
        "skill_vs_climatology_significant": bool(vs_climatology.get("a_better_significant")),
        "skill_vs_naive_significant": bool(vs_naive.get("a_better_significant")) if vs_naive else False,
        "calibration_slope_ok": 0.8 <= calib.get("calibration_slope", -1) <= 1.25,
        "calibration_in_the_large_ok": abs(calib.get("calibration_in_the_large", 9)) <= 0.2,
        "ece_ok": calib.get("ece", 1) <= 0.02,
    }
    historical = all(checks.values())
    live_n = (live or {}).get("n", 0)
    live_ok = bool(live and live_n >= MIN_LIVE_RESOLVED and live.get("brier_skill_vs_climatology", -1) > 0)
    if not historical:
        label = "provisional"
    elif live_ok:
        label = "prospectively supported"
    else:
        label = "historically validated"
    failed = [CRITERIA[k] for k, v in checks.items() if not v]
    note = {
        "provisional": "Do not use for public claims. Failed: " + "; ".join(failed),
        "historically validated": f"Out-of-sample history supports it; only {live_n} resolved live forecasts "
                                  f"(need {MIN_LIVE_RESOLVED}). Present as experimental probabilities.",
        "prospectively supported": "Historical and live evidence agree. Still probabilities, not confirmed predictions.",
    }[label]
    return {"label": label, "checks": checks, "note": note, "live_resolved": live_n}
