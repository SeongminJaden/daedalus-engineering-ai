import json
import os
from pathlib import Path
from projects.manipulator import embodiment_frame_ceramic_transfer as study


def test_registered_goal_and_training_overlap():
    assert study.GOAL==[.438,.159,.041]
    gate=study.admission(study.GOAL,[0.,0.,0.],([[1.,1.,1.]],[[1.,1.,1.]]),
                          [dict(goal_m=study.GOAL,delta_m=study.GOAL)])
    assert not gate["admitted"] and gate["training_delta_gap_m"]==0


def test_frozen_query_and_witnesses():
    path=os.environ.get("FRAME_CERAMIC_REPORT")
    d=json.loads(Path(path).read_text()) if path else study.audit()
    p=d["registration"]
    assert study.io.digest(p)==d["registration_sha256"]
    assert p["ticks"]==16 and p["goal_m"]==study.GOAL
    assert set(d["witnesses"])=={v["execution"] for v in d["decisions"].values() if v["execution"]}
    for w in d["witnesses"].values():
        assert p["admission"]["admitted"]
        r=w["run"]
        if r:
            assert study.io.digest({k:r["trace"][0][k] for k in ("q_rad","qd_rad_s","reference_q_rad")})==p["start_sha256"]
            assert study.io.digest(r["trace"])==r["trace_sha256"]
            assert (w["status"]=="passed")== (all(r["checks"].values()) and all(
                v>=0 for v in w["assessment"]["budget_margins"].values()))
