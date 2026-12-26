import json
import numpy as np
import pytest
from projects.manipulator import embodiment_stepped_thin_commission as m


def test_exact_regeneration():
    assert (json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==m.ARCHIVE.read_bytes()


def test_entire_state_chain():
    d=json.loads(m.ARCHIVE.read_bytes())
    move,hold=d["movement"],d["hold"]
    state=m.advance(move,d["folded_start"],m.rivet.commission.commission.MOTION_GATES)
    if hold:
        assert hold["ticks"]==16 and all(r["reference_q_rad"]==state["reference_q_rad"] for r in hold["trace"])
    state=m.advance(hold,state,hold["checks"] if hold else ())
    assert state==d["release"]
    for leg in d["approach"]:
        assert leg["start"]==state
        state=m.control16.terminal(leg,state,24)
    assert state==d["actual_mark_start"]==d["mark"]["start"]
    if state is None:
        assert d["mark"]["run"] is None and d["mark"]["status"]=="blocked"
    else:
        assert m.source.digest(state)!=d["common_mark_start_sha256"]
        m.control16.terminal(d["mark"],state,16)


def test_frozen_controller_and_changed_plant_from_rest():
    d=json.loads(m.ARCHIVE.read_bytes())
    donor=m.source.radial.bc._changed_forearm_length(m.source.radial.bc.build_arm(),-.02)
    plant,model=[m.source.transfer.wall.section_arm(donor,(40,80,w)) for w in (3.9,4.)]
    j,=[i for i,k in enumerate(model.actuated_joints()) if k.name=="j2_shoulder"]
    trace=d["movement"]["trace"]
    q,v=np.array(trace[0]["q_rad"]),np.array(trace[0]["qd_rad_s"])
    tau=np.array(trace[0]["command"]["applied_nm"])
    np.testing.assert_allclose(m.replay.loaded.payload.torque(model,q,v,np.zeros(6),.15),trace[0]["command"]["requested_nm"],atol=1e-10)
    solve=m.replay.payload.plant(j,.0081162,.15)
    for _ in range(8):
        q,v=m.replay.loaded.replay.SCHEDULE.servo.midpoint_step(plant,q,v,tau,1/256,plant_acceleration=solve)
    np.testing.assert_array_equal(q,trace[1]["q_rad"])
    move=d["movement"]
    move["checks"]["unclipped"]=False
    assert m.advance(move,d["folded_start"],["unclipped"]) is None
    trace[1]["qd_rad_s"][0]+=.00001
    with pytest.raises(ValueError,match="Corrupt"):
        m.advance(move,d["folded_start"],["unclipped"])
