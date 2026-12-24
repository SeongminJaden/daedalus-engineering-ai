import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_residual_start_roster as study


def test_hashes_roster_and_control():
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    old=json.loads(study.prior.ARCHIVE.read_bytes())
    seed=old["initialization"]["seed_rad"]
    assert [(x["name"],x["seed_rad"]) for x in r["rows"]]==[("original",seed),*study.seeds.registered.seeds(seed)]
    assert r["rows"][0]["stock"]==old["initialization"]["stock"]["pairs"]
    assert r["rows"][0]["ik"]==old["initialization"]["ik"] and not r["rows"][0]["passes"]
    assert study.seeds.select(r["rows"])==r["selected"]


def test_independent_static_and_replay_evidence():
    r=json.loads(study.ARCHIVE.read_bytes())
    src=study.prior
    arm=src.source.bc._changed_forearm_length(src.source.bc.build_arm(),-.02)
    measure=src.physics.schedule.stock_evaluator(arm)
    for row in r["rows"]:
        q=np.array(row["ik"]["retarget_q_rad"])
        assert math.dist(forward_kinematics(arm,q).tool_position(),r["task"]["xyz_m"][0])==pytest.approx(row["ik"]["retarget_error_m"])
        if row["stock"] is None:
            assert not row["passes"]
            continue
        pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
        assert pairs==row["stock"] and len(pairs)==10
        tau=src.physics.loaded.payload.torque(arm,q,np.zeros(6),np.zeros(6),r["payload_kg"])
        assert max(abs(tau))==pytest.approx(row["static"]["torque_nm"])
        assert row["passes"]==all(row["checks"].values())
    if r["selected"] is None:
        assert r["first_leg_only"] is None
    else:
        initial=next(row["ik"]["retarget_q_rad"] for row in r["rows"] if row["name"]==r["selected"])
        branches=r["first_leg_only"]
        assert len(branches["baseline"])==len(branches["adapted"])==1
        assert branches["baseline"][0]["request"]["tool_xyz"]==branches["adapted"][0]["request"]["tool_xyz"]
        for rows in branches.values():
            sim=rows[0]["run"]
            if sim:
                assert sim["start"]["q_rad"]==initial
                assert math.dist(forward_kinematics(arm,sim["final"]["q_rad"]).tool_position(),rows[0]["goal_m"])==pytest.approx(sim["metrics"]["error_m"])
            else:
                assert rows[0]["status"] in ("abstained","ik_failed")
