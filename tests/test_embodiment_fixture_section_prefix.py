import json
import pytest
from projects.manipulator import embodiment_fixture_section_prefix as s


def test_previous_and_first_exceeding_samples():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-prefix-v1.json").read_bytes())
    r=d["heavy"]
    w=r["first_violation"]
    arm,_,_=s.ref.inputs("candidate",d["task_id"])
    assert arm.within_limits(w["previous_q_rad"],tol=0)
    actual=arm.limit_violations(w["q_rad"],tol=0)
    assert [v.joint for v in actual]==[v["name"] for v in w["joints"]]
    for saved,orig in zip(w["joints"],actual,strict=True):
        assert abs(saved["signed_excess_rad"])==orig.excess
        assert saved["value_rad"]==w["q_rad"][r["joint_names"].index(orig.joint)]
    assert w["time_s"]-w["previous_time_s"]==pytest.approx(1/192)


def test_same_prefix_and_exact_previous_heavy_run():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-prefix-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-tracking-v1.json",s.PRIOR)
    assert all(v==d["heavy"][k] for k,v in old["cases"][1].items())
    for r in (d["heavy"],d["reference"]):
        assert r["observations"]==25 and r["last_scored_time_s"]==.5
    assert d["reference"]["first_violation"] is None
