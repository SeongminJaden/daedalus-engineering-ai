import json

import numpy as np
import pytest

from projects.manipulator import embodiment_raised_triangle_loaded as m


def test_exact_regeneration():
    assert (json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==m.ARCHIVE.read_bytes()


def test_loaded_releases_and_real_handoffs():
    data=json.loads(m.ARCHIVE.read_text())
    parent=m.source.radial.previous.pinned(m.rivet.ARCHIVE,m.LOAD_SHA)
    base=m.source.radial.previous.pinned(m.control16.ARCHIVE,m.BASE_SHA)
    assert data["payload_kg"]==.15 and data["control_payload_kg"]==.125
    for wall,c in data["routes"].items():
        state=parent["cases"][wall]["release"]
        assert m.source.digest(state)==c["commissioning_release_sha256"]
        for leg in c["approach"]:
            assert leg["start"]==state
            state=m.control16.terminal(leg,state,24)
        assert state==c["own_task_start"]
        assert m.source.digest(state)!=c["control_task_start_sha256"]
        for leg in c["legs"]:
            if state is None:
                assert leg["status"]=="blocked" and leg["run"] is None
            state=m.control16.terminal(leg,state,16)
        assert c["baseline_125g"]==base["routes"][wall]["schedules"]["16"]


def test_loaded_controller_and_plant_witness():
    data=json.loads(m.ARCHIVE.read_text())
    for wall,c in data["routes"].items():
        leg=c["approach"][0]
        arm=m.source.transfer.wall.section_arm(m.source.radial.bc._changed_forearm_length(m.source.radial.bc.build_arm(),-.02),(40,80,float(wall)))
        trace=leg["run"]["trace"]
        q,v=np.array(trace[0]["q_rad"]),np.array(trace[0]["qd_rad_s"])
        ref,ref_v,ref_a=m.loaded.reference([leg["start"]["reference_q_rad"],leg["ik"]["retarget_q_rad"]],[24],0)
        accel=ref_a+36*(ref-q)+12*(ref_v-v)
        j,=[i for i,k in enumerate(arm.actuated_joints()) if k.name=="j2_shoulder"]
        inertia=.0081162
        def request(mass):
            return m.payload.controller.compensate(m.loaded.payload.torque(arm,q,v,accel,mass),accel,j,inertia)
        assert request(.15)==pytest.approx(trace[0]["command"]["requested_nm"],abs=1e-10)
        assert np.linalg.norm(request(.15)-request(.125))>1e-4
        torque=np.array(trace[0]["command"]["applied_nm"])
        for _ in range(8):
            q,v=m.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,torque,1/256,plant_acceleration=m.payload.plant(j,inertia,.15))
        np.testing.assert_array_equal(q,trace[1]["q_rad"])
        np.testing.assert_array_equal(v,trace[1]["qd_rad_s"])
