import json

from projects.manipulator import embodiment_fixture_section_station_transfer as s


def test_target_is_locked_to_second_development_station(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda wall,**kw:(wall,kw))
    for cell in s.CELLS:
        actual,kw=s.transfer(cell)
        assert (actual,kw["controller_wall_mm"],kw["velocity_phase"])==(5.90,*cell)
        assert kw["task_id"]=="panel_rows-02" and kw["support"]==1_805_602.5


def test_replay_failure_cannot_pass_complete_support_check():
    r=dict(status="sampled_joint_travel_violation",fit=None,at_4s=None,criterion={},transfer_position_rms_m=None,clip_counts=[1])
    c=dict(plant_section_mm=[80,100,5.9],peaks={},outcome=dict(structure=None,run=r,sample_count=0,
                                                              task_sha256="test",prefix_sha256="test"))
    out=s.assess(c,dict(dimensions_mm=c["plant_section_mm"]))
    assert out["status"]==r["status"] and not out["completed"]
    assert out["full_support_check"] is None


def test_two_station_controls_and_ratings():
    old=s.ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",s.SOURCE)
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-station-transfer-v1.json").read_bytes())
    assert [(r["indicated_mm"],r["velocity_phase"]) for r in d["cases"]]==list(s.CELLS)
    for c in d["cases"]:
        prior,=(o for o in old["cases"] if (o["actual_mm"],o["indicated_mm"])==(c["actual_mm"],c["indicated_mm"]))
        key="half" if c["velocity_phase"] else "zero"
        assert prior[key]["metrics"]==c["station01"] and prior["ratings"][key]==c["station01_rating"]
        r=c["station02"]
        if r["completed"]:
            assert r["sample_count"]==768
            assert r["full_support_check"]["passes"]==(r["peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"])
