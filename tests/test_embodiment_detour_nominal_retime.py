import hashlib
import json
import numpy as np
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_detour_nominal_retime as study

ARCHIVE=study.source.SOURCE_PATH.with_name("embodiment-detour-nominal-retime-v1.json")


def test_same_design_knots_initial_state_and_time_scaling():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="6986501127ffbefe1ec48dc5e3e5ec07d164d094767eeecdf40089cdb5232303"
    r=json.loads(raw)
    base=json.loads(study.source.SOURCE_PATH.read_bytes())
    assert r["design_sha256"]==base["design_sha256"]
    assert r["reference_sha256"]==study.source.earlier.parent.replay.ticks.parent.digest([base["first_reference"],base["second_reference"]])
    assert r["old_deadlines_s"]==[2.5,2.75,3.375] and r["deadlines_s"]==[3.125,3.375,4.]
    trace=r["stages"][0]["run"]["trace"]
    prior=base["stages"][0]["run"]["trace"]
    assert all(trace[0][k]==prior[0][k] for k in ("q_rad","qd_rad_s"))
    for old_i in range(0,81,4):
        np.testing.assert_allclose(trace[old_i*5//4]["reference_q_rad"],prior[old_i]["reference_q_rad"],atol=1e-14)
    assert r["old_first_clock_error_m"]==trace[80]["task_error_m"]


def test_feedback_and_phase_continuity():
    r=json.loads(ARCHIVE.read_bytes())
    base=json.loads(study.source.SOURCE_PATH.read_bytes())
    replay=study.source.earlier.parent.replay
    stock=replay.ticks.parent.stock
    arm=stock.build_arm()
    arm.link("base_column").genome.section.outer_height_m=.15
    row=r["stages"][0]["run"]["trace"][5]
    a,b=map(np.array,base["first_reference"][:2])
    ref,speed,acc=replay.SCHEDULE.parent.beam.tracking.prior.state(a,b,5/20,20/32)
    q,v=map(np.array,(row["q_rad"],row["qd_rad_s"]))
    np.testing.assert_allclose(inverse_dynamics(arm,q,v,acc+36*(ref-q)+12*(speed-v),2700.),row["command"]["requested_nm"],atol=1e-13)
    for i,s in enumerate(r["stages"]):
        if i:
            assert all(s["run"]["trace"][0][k]==r["stages"][i-1]["run"]["trace"][-1][k] for k in ("q_rad","qd_rad_s"))
        for row,measurement in zip(s["run"]["trace"],s["stock"],strict=True):
            assert len(measurement["pairs"])==10
            assert measurement["state_sha256"]==replay.ticks.parent.digest([r["design_sha256"],row["q_rad"]])
