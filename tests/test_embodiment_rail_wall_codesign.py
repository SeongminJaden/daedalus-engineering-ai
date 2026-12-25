import hashlib
import json

import numpy as np
import pytest

from projects.manipulator import embodiment_rail_wall_codesign as study


ARCHIVE_SHA="c764cd968249d1f6a34e922fa77b61ebc62f50d24346cef5b023057b6b0ff58d"


@pytest.fixture(scope="module")
def result():
    raw=study.ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==ARCHIVE_SHA
    return json.loads(raw)


def test_mass_and_single_changed_geometry(result):
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for w in (3.5,4.):
        arm=study.source.transfer.wall.section_arm(donor,(40,80,w))
        props=result["properties"][str(w)]
        beam=props["beam"]
        t=w/1000
        mass=2700*beam["length_m"]*(.04*.08-(.04-2*t)*(.08-2*t))
        assert beam["mass_kg"]==pytest.approx(mass,rel=1e-12)
        assert props["design_sha256"]==study.source.digest(arm.model_dump(mode="json"))
    assert result["properties"]["4.0"]["com_inertia_kg_m2"]!=result["properties"]["3.5"]["com_inertia_kg_m2"]


def test_replayed_initial_acceleration_and_release(result):
    m=result["candidate"]["movement"]
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    j,=[i for i,k in enumerate(arm.actuated_joints()) if k.name=="j2_shoulder"]
    transfer=study.rail.edge.prior.transfer
    solve=transfer.prior.plant(j,result["rotor_inertia_kg_m2"])
    q,v=map(np.array,(m["trace"][0]["q_rad"],m["trace"][0]["qd_rad_s"]))
    tau=np.array(m["trace"][0]["command"]["applied_nm"])
    np.testing.assert_allclose(tau,transfer.loaded.payload.torque(arm,q,v,np.zeros(6),.125),rtol=0,atol=1e-12)
    for _ in range(8):
        q,v=transfer.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,tau,1/256,plant_acceleration=solve)
    np.testing.assert_array_equal(q,m["trace"][1]["q_rad"])
    hold=result["candidate"]["hold"]
    assert bool(hold)==all(m["checks"][k] for k in study.commission.MOTION_GATES)
    if hold:
        assert all(hold["trace"][0][k]==m["trace"][-1][k] for k in study.rail.STATE)
    start=result["candidate"]["released_state"]
    for row in result["candidate"]["legs"]:
        assert row["start"]==start
        start=None
        if row["status"]=="passed":
            run=row["outcome"]["run"]
            assert all(run["checks"].values())
            start={k:run["trace"][-1][k] for k in study.rail.STATE}


def test_decision_requires_both_budget_and_complete_sequence(result):
    for k,s in result["summaries"].items():
        assert s["eligible"]==(s["mission_pass"] and s["combined_mass_kg"]<=result["mass_cap_kg"])
        assert (k in result["eligible_wall_mm"])==s["eligible"]
    assert result["summaries"]["3.5"]["mass_pass"]
    assert not result["summaries"]["4.0"]["mass_pass"]
