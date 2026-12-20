import json
from projects.manipulator import embodiment_fixture_section_adoption_zero as s
from projects.manipulator import embodiment_fixture_section_adoption_transfer as parent


def test_schedules_hold_task_and_rating_fixed(monkeypatch):
    monkeypatch.setattr(parent,"measure",lambda actual,**kwargs:(actual,kwargs))
    for reading in parent.READINGS:
        assert parent.simulate(reading,phase=0.)==(5.90,dict(controller_wall_mm=reading,velocity_phase=0.,
                          support=1_823_289.3,adoption_updates=3,task_id="panel_rows-02"))
        assert parent.simulate(reading)[1]["velocity_phase"]==.5


def test_control_hash_and_direct_check():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-zero-v1.json").read_bytes())
    half=s.ref.frozen("embodiment-fixture-section-adoption-transfer-v1.json",s.HALF_SHA)
    matched=s.ref.frozen("embodiment-fixture-section-station-matched-v1.json",parent.MATCHED_SHA)
    assert d["velocity_phase"]==0. and d["half_origin_sha256"]==s.HALF_SHA
    for row,h,contrast in zip(d["cases"],half["cases"],d["origin_comparisons_three_updates"],strict=True):
        reading=row["indicated_mm"]
        four,=(r["station02"] for r in matched["cases"] if (r["indicated_mm"],r["velocity_phase"])==(reading,0.))
        a=row["three_updates"]
        assert row["four_updates"]==four and row["same_prefix_and_fit_verified"]
        assert a["prefix_sha256"]==four["prefix_sha256"] and a["run"]["fit"]==four["fit"]
        assert a["rating"]["passes"]==(a["peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"])
        assert contrast["zero_minus_half_terminal_m"]==a["run"]["at_4s"]["position_norm_m"]-h["three_updates"]["run"]["at_4s"]["position_norm_m"]
