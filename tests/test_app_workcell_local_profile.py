import pytest

from scripts.profile_app_workcell_preflight import profile, rss_bytes, worker


def test_rss_units_and_bounds():
    assert rss_bytes(100,"darwin")==100
    assert rss_bytes(100,"linux")==102400
    with pytest.raises(ValueError):
        rss_bytes(100,"unknown")
    with pytest.raises(ValueError):
        profile(4)
    with pytest.raises(ValueError):
        worker("unknown.glb")


def test_worker_measures_only_pinned_input():
    d=worker("complex-workcell-001.glb")
    assert d["triangles"]==167370
    assert d["preflight_seconds"]>0 and d["process_peak_rss_bytes"]>0
