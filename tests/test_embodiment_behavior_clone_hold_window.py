import json
import numpy as np
import pytest
from core.assembly import gravity_vector,joint_torques
from projects.manipulator import embodiment_behavior_clone_hold_window as m


@pytest.mark.parametrize("mode",["matched","stale"])
def test_complete_issue_window_and_physical_plant(mode):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-hold-window-v1.json").read_text())
    m.fb.bc.verify(d)
    src=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    leg=m.fb.dynamics.load(m.previous.SOURCE,src["source_sha256"])
    pair=m.fb.dynamics.load(m.previous.leg.SOURCE,leg["source_sha256"])
    catalog=m.fb.dynamics.load(m.previous.leg.previous.thin.SOURCE,pair["source_sha256"])
    arm=m.access.geometry(m.access.loaded.model.source.matched.inputs()[-2],catalog["sections"])
    r=d["cases"][mode]
    assert r["eligible"]==src["cases"][mode]["eligible"]==(mode=="matched")
    assert r["sensor_readings"] is None
    samples=r["samples"]
    assert len(samples)==12 and [s["tick"] for s in samples]==list(range(r["first_tick"],r["end_tick_exclusive"]))
    assert samples[-1]["applied_minus_static_nm"]==src["cases"][mode]["last_issued"]["applied_minus_static_nm"]
    for s in samples:
        static=joint_torques(arm,s["q_rad"],m.access.loaded.model.source.DENSITY,tip_force_n=.25*gravity_vector())
        assert np.array_equal(static,s["static_nm"])
        assert np.array_equal(np.array(s["applied_nm"])-static,s["applied_minus_static_nm"])
    assert r["summary"]==m.summarize(samples,[j.name for j in arm.actuated_joints()],src["registered_sensor_error_nm"])
