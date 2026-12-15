import numpy as np
import pytest

from geolab import scoring


def test_brier_known_values():
    assert scoring.brier([1, 0], [1, 0]) == 0
    assert scoring.brier([0, 1], [1, 0]) == 1
    assert scoring.brier([0.5, 0.5], [1, 0]) == pytest.approx(0.25)


def test_log_loss_clips_extremes():
    assert np.isfinite(scoring.log_loss([0.0, 1.0], [1, 0]))


def test_auc_matches_definition_with_ties():
    p, y = [0.1, 0.4, 0.4, 0.8], [0, 0, 1, 1]
    # pairs (pos, neg): (0.4,0.1)=1, (0.4,0.4)=0.5, (0.8,0.1)=1, (0.8,0.4)=1 -> 3.5/4
    assert scoring.roc_auc(p, y) == pytest.approx(0.875)


def test_murphy_identity_exact_when_forecasts_constant_within_bins():
    rng = np.random.default_rng(0)
    p = rng.choice([0.05, 0.25, 0.55, 0.85], size=5000)
    y = (rng.random(5000) < p).astype(int)
    d = scoring.murphy_decomposition(p, y)
    assert d["brier_from_decomposition"] == pytest.approx(d["brier"], abs=1e-12)


def test_skill_of_reference_is_zero():
    assert scoring.brier_skill([0.3, 0.3], [1, 0], [0.3, 0.3]) == pytest.approx(0)


@pytest.mark.parametrize("p,y", [([1.2], [1]), ([0.5], [2]), ([np.nan], [1]), ([0.5, 0.5], [1])])
def test_rejects_bad_inputs(p, y):
    with pytest.raises(ValueError):
        scoring.brier(p, y)
