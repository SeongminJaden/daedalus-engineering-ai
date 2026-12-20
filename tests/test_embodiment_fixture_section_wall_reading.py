from copy import deepcopy
import json
import pytest

from projects.manipulator import embodiment_fixture_section_wall_reading as s


def controls():
    return s.transfer.ref.frozen("embodiment-fixture-section-wall-transfer-v1.json",s.ZERO_SHA)["cases"]


def test_change_only_controller_geometry(monkeypatch):
    kw = {}
    def measure(wall, **params):
        kw.update(params)
        return wall
    monkeypatch.setattr(s.transfer,"measure",measure)
    monkeypatch.setattr(s.transfer,"summarize",lambda *x:x)
    assert s.replay((3,2000000.))==(6.1,3,2000000.)
    assert kw==dict(controller_wall_mm=6.08,velocity_phase=0.,support=1800000.,task_id="panel_rows-02",adoption_updates=3)


def test_failure_and_unmatched_fit_timing():
    ref=controls()[0]
    r=deepcopy(ref)
    r["run"]["fit"]["update_index"]+=1
    with pytest.raises(ValueError,match="timing"):
        s.compare(ref,r)
    r.update(complete=False,joint_pass=False)
    r["run"]["fit"]=None
    result=s.compare(ref,r)
    assert not result["low_joint_pass"] and result["low_minus_matched"] is None
    assert result["same_raw_history_across_readings"] is None


def test_archive_replays_comparison():
    d=json.loads((s.transfer.ref.ROOT/"embodiment-fixture-section-wall-reading-v1.json").read_bytes())
    assert d["common_prefit_history_and_fit_verified"] and d["indicated_mm"]==6.08
    for m,l,c in zip(controls(),d["cases"],d["comparisons"],strict=True):
        assert c==s.compare(m,l)
        assert c["same_fit_timing_verified"] and not c["same_raw_history_across_readings"]
        assert l["run"]["width_height_wall_mm"]==[80,100,6.1]
        assert l["reserve_pass"]==(l["nominal_upper_pass"] and l["effective_margin_nm_rad"]>=d["required_margin_nm_rad"])
