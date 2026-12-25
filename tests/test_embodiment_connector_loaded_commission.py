import hashlib
import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_connector_loaded_commission as study


ARCHIVE_SHA = "e6fefc8134eeb6bcc4799e10e97531e064109a77b2a57fb4460a961a1a260fcd"


@pytest.fixture(scope="module")
def report():
    payload = study.ARCHIVE.read_bytes()
    assert hashlib.sha256(payload).hexdigest()==ARCHIVE_SHA
    doc = json.loads(payload)
    assert (json.dumps(doc,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==payload
    return doc


def test_no_observation_on_blocked_release():
    row = study.run_site(None,None,None,None,None,None,None)
    assert row==dict(status="blocked_commissioning",request=None,decision=None,ik=None,run=None)


def test_loaded_phase_witnesses(report):
    donor = study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm = study.source.transfer.wall.section_arm(donor,(40,80,3.5))
    parts = study.edge.prior.transfer.prior.sizing.references()
    joint, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    for part,c in report["cases"].items():
        inertia = parts[part]["ideal_output_rotor_inertia_kg_m2"]
        solve = study.payload.plant(joint,inertia,.150)
        m = c["movement"]
        assert study.source.digest(m["trace"])==m["trace_sha256"]
        first,second = m["trace"][:2]
        q,v = map(np.array,(first["q_rad"],first["qd_rad_s"]))
        tau = np.array(first["command"]["applied_nm"])
        np.testing.assert_allclose(tau,study.loaded.payload.torque(arm,q,v,np.zeros(6),.150),rtol=0,atol=1e-12)
        assert max(abs(tau-study.loaded.payload.torque(arm,q,v,np.zeros(6),.125)))>.01
        for _ in range(8):
            q,v = study.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,tau,1/256,plant_acceleration=solve)
        np.testing.assert_array_equal(q,second["q_rad"])
        np.testing.assert_array_equal(v,second["qd_rad_s"])
        assert c["required"]==3
        hold = c["hold"]
        if hold:
            assert all(hold["trace"][0][k]==m["trace"][-1][k] for k in study.commission.STATE)
            assert bool(c["release"])==all(hold["checks"].values())
        if c["release"]:
            release = c["release"]
            assert all(release[k]==hold["trace"][-1][k] for k in study.commission.STATE)
            assert c["release_sha256"]!=c["conditional_start_sha256"]
            tool = forward_kinematics(arm,release["q_rad"]).tool_position().tolist()
            for name,row in c["sites"].items():
                task = row["task"]
                assert task["request"]==dict(tool_xyz=tool,goal_xyz=report["goals_m"][name])
                if task["run"]:
                    assert all(task["run"]["trace"][0][k]==release[k] for k in study.commission.STATE)
                    assert task["run"]["passed"]==all(task["run"]["checks"].values())
        else:
            assert all(r["task"]["status"]=="blocked_commissioning" for r in c["sites"].values())


def test_conditional_controls_and_source_clocks(report):
    original = study.source.radial.previous.pinned(study.payload.ARCHIVE,study.SHA)
    assert report["commissioning_ticks"]==[64,16] and report["task_ticks"]==16 and report["payload_kg"]==.150
    for part,c in report["cases"].items():
        assert set(c["sites"])==set(original["cases"][part]["sites"])
        assert c["passed"]==sum(row["task"]["status"]=="passed" for row in c["sites"].values())
        for name,row in c["sites"].items():
            control = original["cases"][part]["sites"][name]
            assert row["conditional_150g"]==control["loaded"]
            assert row["conditional_trace_sha256"]==control["run"]["trace_sha256"]
        assert c["movement"]["checks"]["unclipped"]==(c["movement"]["clipped_commands"]==0)
        assert bool(c["hold"])==all(c["movement"]["checks"][k] for k in study.commission.MOTION_GATES)
