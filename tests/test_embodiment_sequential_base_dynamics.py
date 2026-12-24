import hashlib
import json
import numpy as np
import pytest
from physics.dynamics.equations import mass_matrix, inverse_dynamics
from projects.manipulator import embodiment_sequential_base_dynamics as study

ARCHIVE = study.REPAIR_PATH.with_name("embodiment-sequential-base-dynamics-v1.json")


def test_paired_roster_and_state_carry():
    raw = ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "f32a96e7a195d6595dbf79721c290034b929d3aa3f90392240bc02b9b576821c"
    data=json.loads(raw)
    assert len(data["runs"])==4
    for case in data["runs"]:
        first, second = case["rows"]
        assert first["start_q_rad"]==data["seed_q_rad"]
        assert first["request"]==case["baseline"][0]["request"]
        assert first["gate"]==case["baseline"][0]["gate"]
        for row in case["rows"]:
            if row["run"]:
                assert row["run"]["completed"] and row["end_q_rad"]==row["run"]["trace"][-1]["q_rad"]
        if first["status"]=="pass":
            assert second["start_q_rad"]==first["end_q_rad"]
            assert second["start_qd_rad_s"]==first["end_qd_rad_s"]
        else:
            assert second["status"]=="blocked_by_prior_waypoint" and second["request"] is None


def test_changed_inertia_in_controller_and_plant():
    case=json.loads(ARCHIVE.read_bytes())["runs"][0]
    parent=study.baseline.stock._changed_forearm_length(study.baseline.stock.build_arm(),-.02)
    arm=parent.model_copy(deep=True)
    arm.link("base_column").genome.section.outer_height_m=.15
    assert study.digest(arm.model_dump(mode="json"))==case["identities"]["plant"]
    leg=case["rows"][0]
    trace=leg["run"]["trace"]
    tick=5
    q,v=map(np.array,(trace[tick]["q_rad"],trace[tick]["qd_rad_s"]))
    delta=mass_matrix(arm,q,2700.)-mass_matrix(parent,q,2700.)
    assert np.count_nonzero(delta)==1 and delta[0,0]>0
    ref,speed,acc=study.paired.seq.schedule.parent.beam.tracking.prior.state(
        np.array(leg["start_q_rad"]),np.array(leg["ik"]["q_rad"]),tick/20,.625)
    desired=acc+36*(ref-q)+12*(speed-v)
    command=trace[tick]["command"]
    np.testing.assert_array_equal(command["requested_nm"],inverse_dynamics(arm,q,v,desired,2700.))
    assert not np.allclose(command["requested_nm"],inverse_dynamics(parent,q,v,desired,2700.))
    for _ in range(8):
        q,v=study.paired.seq.schedule.servo.midpoint_step(arm,q,v,np.array(command["applied_nm"]),1/256)
    np.testing.assert_array_equal(q,trace[tick+1]["q_rad"])


def test_wrong_design_transfer_refused():
    case=json.loads(ARCHIVE.read_bytes())["runs"][0]
    arm=study.baseline.stock._changed_forearm_length(study.baseline.stock.build_arm(),-.02)
    model=study.paired.bundle.pinned(study.paired.bundle.DEFAULT,study.paired.bundle.BUNDLE_SHA)["model"]
    with pytest.raises(ValueError,match="Unregistered"):
        study.transferred_request(arm,arm,model,case["identities"],[0.]*6,[0.]*3)
