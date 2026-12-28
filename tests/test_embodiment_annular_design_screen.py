import pytest
from projects.manipulator import embodiment_annular_design_screen as study


def test_abstention_never_reaches_ik_and_blocked_start_reused():
    rows=study.fmt.read(study.fmt.ROOT,*study.SOURCE)["rows"]
    calls=[]
    def unavailable(xyz,seed):
        calls.append(xyz)
        return dict(status="ik_failed",ik=None,static=None)
    r=study.screen(rows,[0.]*6,unavailable)
    assert len(calls)==6 and len(r["requests"])==24
    assert r["counts"]=={"blocked_start_ik_failed":12,"policy_abstained":12}
    assert all(row["target"] is None and row["dynamic_pass"] is None for row in r["requests"])


def test_world_waypoint_and_start_seed_continuity():
    rows=study.fmt.read(study.fmt.ROOT,*study.SOURCE)["rows"][:2]
    seeds=[]
    def passes(xyz,seed):
        seeds.append(seed)
        return dict(status="static_pass",ik=dict(retarget_q_rad=[1.]*6),static=dict(eligible=True))
    d=study.screen(rows,[0.]*6,passes)
    assert seeds==[[0.]*6,[1.]*6,[1.]*6]
    assert d["requests"][0]["waypoint_m"]!=d["requests"][1]["waypoint_m"]
    for r,source in zip(d["requests"],rows,strict=True):
        assert r["waypoint_m"]==pytest.approx([a+b for a,b in zip(source["tool_m"],source["label_m"])])


def test_registered_arms_have_partial_static_coverage():
    r=study.report()
    assert r["cases"]["125.462_mm"]["counts"]["static_pass"]==7
    assert r["cases"]["145.462_mm"]["counts"]["static_pass"]==5
    for case in r["cases"].values():
        assert sum(case["counts"].values())==24 and case["counts"]["policy_abstained"]==12
        for row in case["requests"]:
            if row["status"]=="static_pass":
                assert all(row["target"]["static"]["checks"].values())
                assert all(case["start_witnesses"][row["start_id"]]["static"]["checks"].values())
