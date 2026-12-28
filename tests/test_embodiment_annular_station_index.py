from copy import deepcopy
import pytest
from projects.manipulator import embodiment_annular_station_index as study


def test_first_common_uses_registered_order_and_identical_goal():
    cases=study.fmt.read(study.fmt.ROOT,*study.SOURCE)["cases"]
    a,b=study.first_common(cases)
    assert (a["station"],a["direction"],a["radius_m"])==(2,-1,.06)
    assert a["waypoint_m"]==b["waypoint_m"]
    b["waypoint_m"]=[0.,0.,0.]
    with pytest.raises(ValueError,match="query"):
        study.first_common(cases)


@pytest.mark.parametrize("stop,expected",[("approach",1),("hold",2),(None,3)])
def test_no_reset_and_blocked_suffix(stop,expected):
    doc=study.arms.io.pinned(study.arms.SHORT)
    state=doc["release"]
    ref=doc["tasks"]["encoder"]["run"]
    calls=[]
    def move(s,q,g,ticks):
        phase=("approach","hold","index")[len(calls)]
        assert s==(state if not calls else {k:calls[-1]["trace"][-1][k] for k in state})
        cur=deepcopy(ref)
        cur["checks"].update(terminal_joint=True,terminal_speed=True,tracking=True)
        cur["trace"][-1]["qd_rad_s"][0]=len(calls)+.123
        cur["trace_sha256"]=study.fmt.digest(cur["trace"])
        if phase==stop:
            cur["checks"]["unclipped"]=False
        calls.append(cur)
        return cur
    w=dict(ik=dict(retarget_q_rad=[0.]*6),world_xyz_m=[0.]*3)
    out=study.execute(state,w,w,w["world_xyz_m"],doc["plan"]["design"],doc["plan"],move)
    assert len(calls)==expected
    assert (out["index"] is None)==(stop is not None)
    assert (out["station_release"] is None)==(stop is not None)


def test_archived_station_trace_handoffs_and_gates():
    import json

    path = study.fmt.ROOT / "embodiment-annular-station-index-v1.json"
    report = json.loads(path.read_text())
    assert study.fmt.digest(report["plan"]) == report["plan_sha256"]
    for case in report["cases"].values():
        assert case["status"] == "passed"
        state = case["start"]
        for phase in ("approach", "hold", "index"):
            run = case[phase]["run"]
            assert all(case[phase]["checks"].values())
            study.arms.loaded.enc.comparison.verify_trace(run, state)
            state = {key: run["trace"][-1][key] for key in state}
            if phase == "hold":
                assert state == case["station_release"]
