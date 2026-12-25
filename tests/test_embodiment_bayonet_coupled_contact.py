import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_lateral_rotor_replay as rotor
from projects.manipulator import embodiment_bayonet_coupled_contact as study


def test_archive_reproduction_without_policy_or_scalar_replay(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected policy fitting or scalar contact simulation")
    monkeypatch.setattr(study.touch.governor,"simulate",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode() == study.ARCHIVE.read_bytes()


def test_actual_release_unilateral_contact_and_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    parent=study.touch.source.radial.previous.pinned(study.touch.ARCHIVE,study.drift.SHA)
    trace=d["trace"]
    assert d["trace_sha256"]==study.touch.source.digest(trace)
    assert trace[0]["q_rad"]==parent["case"]["state"]["q_rad"]
    assert trace[0]["qd_rad_s"]==parent["case"]["state"]["qd_rad_s"]
    assert trace[0]["force_n"]==0 and trace[-1]["command"] is None
    assert d["status"]=="completed" and len(trace)==301
    assert d["applied_peak_nm"]<=3.5 and not d["raw_pass"] and not d["original_guarded_pass"]
    for r in trace:
        assert r["force_n"]==pytest.approx(1600*max(0.,r["depth_m"]))
        if r["command"]:
            c=r["command"]
            assert c["interval_n"][0]<=c["thrust_n"]<=c["interval_n"][1]


def test_midpoint_with_independent_reaction_virtual_work():
    d=json.loads(study.ARCHIVE.read_bytes())
    donor=study.touch.source.radial.bc._changed_forearm_length(study.touch.source.radial.bc.build_arm(),-.02)
    arm=study.touch.source.transfer.wall.section_arm(donor,(40,80,3.5))
    solve=rotor.plant(1,d["identity"]["inertia_kg_m2"])
    row=max(d["trace"][:-1],key=lambda r:r["force_n"])
    q,v=np.asarray(row["q_rad"]),np.asarray(row["qd_rad_s"])
    applied=np.asarray(row["command"]["applied_nm"])
    def acceleration(q,v):
        y=lambda p: forward_kinematics(arm,p).tool_position()[1]
        grad=np.asarray([(y(q+e)-y(q-e))/2e-6 for e in np.eye(6)*1e-6])
        return solve(arm,q,v,applied-grad*1600*max(y(q)-.183,0.),2700.)
    a0=acceleration(q,v)
    vm=v+.0005*a0
    am=acceleration(q+.0005*v,vm)
    next_state=d["trace"][row["tick"]+1]
    np.testing.assert_allclose(q+.001*vm,next_state["q_rad"],atol=1e-10,rtol=0)
    np.testing.assert_allclose(v+.001*am,next_state["qd_rad_s"],atol=1e-8,rtol=0)
