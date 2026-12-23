import json
import numpy as np
import pytest
from projects.manipulator import embodiment_demo_clone_rollout as model


@pytest.fixture(scope="module")
def data():
    return model.study()


def test_wire_contract_and_byte_reproduction(data):
    path=model.source.DATA/"embodiment-demo-clone-rollout-v1.json"
    assert path.read_bytes()==(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert data["split"]=="development" and len(data["runs"])==6
    row=data["runs"][1]["rows"][1]
    request=dict(row["request"],goal_xyz=[0.,0.,0.])
    with pytest.raises(ValueError,match="Invalid request"):
        model.adapter.infer(request)
    with pytest.raises(ValueError,match="checkpoint file"):
        model.adapter.contract(path)


def test_gain_one_control_matches_existing_rollout(data):
    control=list(model.rollout.rollout_rows(model.source.DATA/model.TEACHER,
                 model.source.DATA/model.source.SOURCE,.05,expected_split="development"))
    actual=[(c,r) for c in data["runs"] if c["policy"]=="teacher" for r in c["rows"]]
    assert len(control)==len(actual)==84
    for (c,r),old in zip(actual,control,strict=True):
        assert (c["design_sha256"],r["time_s"],r["q_rad"],r["error_m"],r["static_holding_nm"])==(
            old["design_sha256"],old["time_s"],old["q_rad"],old["goal_error_m"],old["static_holding_torque_nm"])


def test_clone_requeries_achieved_state_and_preserves_failed_ticks(data):
    weights=np.array(data["checkpoint_contract"]["weights"])
    for teacher,clone,failed in zip(data["runs"][::2],data["runs"][1::2],[14,19,20],strict=True):
        assert teacher["design_sha256"]==clone["design_sha256"]
        assert len(clone["failed_ticks"])==failed and clone["terminal_tick"]==27
        assert clone["terminal_goal_pass"] and all(r["torque_pass"] for r in clone["rows"])
        for i,r in enumerate(clone["rows"]):
            assert r["request"]["tool_xyz"]==r["tool_before_m"]
            assert r["request"]["goal_xyz"]==teacher["rows"][i]["goal_m"]
            expected=(np.array(r["goal_m"])-r["tool_before_m"])@weights
            np.testing.assert_array_equal(r["response"]["tool_delta_xyz_m"],expected)
            if i:
                assert r["q_before_rad"]==clone["rows"][i-1]["q_rad"]
                assert max(map(abs,r["velocity_rad_s"]))<=1+1e-12
