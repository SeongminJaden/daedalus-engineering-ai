import pytest
from scripts import draft_workcell_pin_tolerance as study


def test_source_must_pass_and_candidate_must_lose_margin():
    m = dict(schema="daedalus.complex_bore_return.v1", rows=[dict(node="bushing", samples=[
        dict(offset_um=18, heading_deg=0, source_um=2, supplied_um=.5),
        dict(offset_um=20, heading_deg=0, source_um=-1, supplied_um=-2)])])
    w = study.witness(m, [.5, .25, .25])
    assert w["source_lower_um"] == 1 and w["candidate_lower_um"] == -.5
    assert study.witness(m, [0, 0, 0]) is None
    with pytest.raises(ValueError):
        study.draft({}, b"invalid", [1, 1, 1])


def test_missing_samples_do_not_become_a_finding():
    m = dict(schema="daedalus.complex_bore_return.v1", rows=[dict(node="missing", samples=[])])
    assert study.witness(m, [1, 1, 1]) is None
