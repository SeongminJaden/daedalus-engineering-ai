import pytest
from scripts import screen_workcell_friction_envelope as study


def test_intersection_and_invalid_friction():
    assert study.intersect(None, .4) is None
    assert study.intersect(dict(min_m_s2=5., max_m_s2=8.), .4) is None
    assert study.intersect(dict(min_m_s2=0., max_m_s2=2.), .4)["upper_limit"] == "tipping"
    assert study.intersect(dict(min_m_s2=0., max_m_s2=None), .4)["max_m_s2"] == pytest.approx(.4*study.G)
    for mu in (-1, float("nan"), True):
        with pytest.raises(ValueError):
            study.intersect(None, mu)


def test_synthetic_limits_and_no_contact():
    cases = study.controls()["cases"]
    assert cases["identity"]["combined"]["candidate"]["upper_limit"] == "sliding"
    assert cases["edge_tipping"]["combined"]["candidate"]["upper_limit"] == "tipping"
    assert cases["edge_sliding"]["combined"]["candidate"]["upper_limit"] == "sliding"
    assert cases["overhang"]["combined"]["candidate"] is None
