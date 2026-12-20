import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_four as s


def test_four_update_modes_and_upper_endpoint(monkeypatch):
    orig=dict(completed=True,prefix_sha256="x",sample_count=768,status="completed",transfer_rms_m=0.,terminal={},clip_counts=[],dwell={})
    monkeypatch.setattr(s,"assess",lambda case,prior:dict(orig))
    out=dict(updates_to_adopt=4,task_sha256=s.recovery.TASK_SHA,structure=dict(finite_solution=True,minimum_nm_rad=100000.,maximum_nm_rad=200000.))
    assert s.evaluate(0.,out,[{},{}],{},orig,200000.,5.88)["passes_resized_support"]
    assert not s.evaluate(0.,out,[{},{}],{},orig,200001.,5.88)["passes_resized_support"]
    with pytest.raises(ValueError,match="witness"):
        s.evaluate(0.,out,[{},{}],{},dict(orig,prefix_sha256="altered"),200000.,5.88)
    with pytest.raises(ValueError,match="configuration"):
        s.evaluate(0.,dict(out,updates_to_adopt=3),[{},{}],{},orig,200000.,5.88)


def test_recovered_intervals_and_remaining_inventory():
    d=json.loads((s.recovery.ref.ROOT/"embodiment-fixture-section-wall-four-v1.json").read_bytes())
    assert d["remaining_unassessed_cases"]==[[5.9,0.],[5.9,.5],[5.92,0.],[5.92,.5]]
    assert len(d["cases"])==2 and d["updates"]==4
    for r in d["cases"]:
        assert r["archived_metrics_and_peaks_verified"] and not r["full_trace_hash_verified"]
        assert r["passes_resized_support"] and r["effective_margin_nm_rad"]>=d["required_effective_margin_nm_rad"]
        assert r["resized_peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"]
