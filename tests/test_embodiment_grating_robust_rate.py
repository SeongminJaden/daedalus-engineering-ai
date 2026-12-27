import pytest

from projects.manipulator import embodiment_grating_robust_rate as study


def test_signed_interval_with_negative_leverage_and_empty_robust_case():
    rows = [dict(id=1, shoulder_nm=-3., coefficient_m2=-1., other_nm=.5)]
    got = study.robust_interval(rows, 1., .1)
    assert got["min_n_m"] == pytest.approx(2/.9)
    assert got["max_n_m"] == pytest.approx(4/1.1)
    assert study.robust_interval(rows, 1., .5) is None
    assert study.robust_interval([dict(rows[0], other_nm=2)], 1., .1) is None


def test_integer_choice_matches_full_signed_band():
    doc = study.audit()
    lo, hi = (doc["robust_nominal_interval_n_m"][k] for k in ("min_n_m","max_n_m"))
    for c in doc["candidates"]:
        assert c["passing"] == (lo <= c["properties"]["rate_n_m"] <= hi)
    assert doc["selected"]["turns"] == 23
    assert doc["prior_nominal_worst_reference_nm"] > doc["torque_cap_nm"]
    assert len(doc["historical_24_turn_weak_closed_loop_peaks_nm"]) == 2
