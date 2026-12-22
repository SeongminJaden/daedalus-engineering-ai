import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_cartesian_arch_origins as study


def report():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-arch-origins-v1.json").read_bytes())


def test_frozen_pre_ik_targets_policy_pairing_and_gain_lock():
    r=report()
    assert study.family.digest(study.protocol())==study.PROTOCOL_SHA256==r["protocol_sha256"]
    prior=study.family.base.retime.policy.segments.load(*study.SOURCE)
    assert prior["decision_sha256"]==study.LOCK and all(c["selected"]==[36,12] for c in prior["decision"]["choices"].values())
    assert set(study.ORIGINS_MM).isdisjoint(study.family.bc.ORIGINS)
    assert r["sources"][study.SOURCE[0]]==study.SOURCE[1] and len(r["runs"])==16
    ids=set()
    for origin,ref in zip(study.ORIGINS_MM,r["references"],strict=True):
        points=[[sum(v)/1000 for v in zip(origin,off,strict=True)] for off in study.family.bc.FAMILIES["held_out"]["arch"]]
        assert ref["target_base_m"]==points and ref["task_id"]==study.family.digest(["arch",points])
        ids.add(ref["task_id"])
        rows=[x for x in r["runs"] if x["task_id"]==ref["task_id"]]
        assert {(x["shape"],x["policy"]) for x in rows}=={(s,n) for s in ("50x70x2","40x80x2") for n in ("teacher","clone")}
        for x in rows:
            assert x["split"]=="held_out" and (x["kp"],x["kd"])==(36,12)
            assert x["reference_sha256"]==study.family.digest(ref["policies"][x["policy"]])
            timing=ref["retiming"][x["policy"]]
            if timing["status"]!="bounded":
                assert x["run"] is x["structural"] is None
                continue
            assert x["segment_s"]==2*timing["minimum_common_segment_s"]
            assert [s["time_s"] for s in x["run"]["sites"]]==[i*x["segment_s"] for i in range(4)]
            assert study.family.digest(x["run"])==x["feedback_sha256"]
            assert x["run"]["passes_all"]==all(s["passes"] is True for s in x["run"]["sites"])
    assert len(ids)==4 and ids.isdisjoint(ref["task_id"] for ref in prior["held_out_references"])


def test_beam_witnesses_recomputed_from_changed_geometry_and_applied_torque():
    r=report()
    for x in r["runs"]:
        if x["structural"] is None:
            continue
        dims=tuple(map(int,x["shape"].split("x")))
        arm=study.wall.section_arm(study.family.bc._changed_forearm_length(study.family.bc.build_arm(),.02),dims)
        assert study.family.digest(arm.model_dump(mode="json"))==x["design_sha256"]
        sec=x["beam"]
        beam=(sec["length_m"],sec["ei_y_nm2"],sec["ei_z_nm2"])
        elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        for k,w in x["structural"]["peaks"].items():
            q,v,tau=(np.array(w[field]) for field in ("q_rad","qd_rad_s","applied_nm"))
            a=study.family.base.fb.forward_dynamics(arm,q,v,tau,2700.)
            np.testing.assert_allclose(a,w["qdd_rad_s2"],rtol=0,atol=1e-11)
            out,error=study.wall.structure.response(arm,beam,elbow,q,v,a,tau)
            assert error<1e-8 and out[k]==pytest.approx(w[k],rel=1e-12)
