import pytest

from scripts import workcell_cable_dropout as study


def test_run_bound_matches_every_loss_location():
    for n in range(20):
        row = study.bounds(.001 + (n + .5)/500, 500, 1)
        worst = min((max(i, n-i-1) for i in range(n)), default=0)
        assert row["longest_run_lower_bound"] == worst
    with pytest.raises(ValueError):
        study.bounds(.03, 1000, 1)


def test_minimum_integer_rates_and_unresolved_source():
    flat, tilted, uncertain = study.report()["rows"]
    assert uncertain == dict(tilt_deg=2.5, status="source_clearance_unproven")
    for row, rate in ((flat, 243), (tilted, 429)):
        assert row["sufficient_integer_hz"]["consecutive_after_loss"] == rate
        assert study.bounds(row["common_duration_s"], rate-1, 1)["longest_run_lower_bound"] == 4
        assert study.bounds(row["common_duration_s"], rate, 1)["longest_run_lower_bound"] == 5
    assert tilted["one_loss"][2] == dict(hz=300, guaranteed_ticks=7, retained=6, longest_run_lower_bound=3)
