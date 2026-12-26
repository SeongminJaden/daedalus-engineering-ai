import copy
import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_stepped_corrected_route as study


def test_byte_regeneration():
    encoded = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert (encoded + "\n").encode() == study.ARCHIVE.read_bytes()


def test_release_tamper_and_blocked_control():
    receipt = study.source.radial.previous.pinned(study.corrected.ARCHIVE, study.RELEASE_SHA)
    assert study.validated_release(receipt) == receipt["release"]
    tampered = copy.deepcopy(receipt)
    tampered["hold"]["trace"][-1]["qd_rad_s"][0] += 1e-5
    with pytest.raises(ValueError,match="Corrupt"):
        study.validated_release(tampered)
    receipt["hold"]["checks"]["terminal_joint"] = False
    receipt["release"] = None
    assert study.validated_release(receipt) is None


def test_joint_feedback_requests_handoffs_and_torque():
    data = json.loads(study.ARCHIVE.read_bytes())
    state = data["release"]
    donor = study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    plant, model = [study.source.transfer.wall.section_arm(donor,(40,80,w)) for w in (3.9,4.)]
    for leg, nominal, ticks in zip(data["legs"], data["nominal"], data["ticks"], strict=True):
        assert nominal["goal_m"] == leg["goal_m"] and nominal["status"] == "passed"
        if state is None:
            assert leg["status"]=="blocked" and leg["policy"] is leg["run"] is None
        else:
            start_q = np.asarray(state["q_rad"])
            tool = forward_kinematics(plant,start_q).tool_position()
            assert leg["request"]["tool_xyz"]==tool.tolist()
            if leg["run"]:
                run=leg["run"]
                assert set(leg["gates"]) == set(run["checks"]) - study.timing.COMMISSIONING_DIAGNOSTICS
                assert all(leg["gates"][g]==run["checks"][g] for g in leg["gates"])
                cmd=run["trace"][0]["command"]
                np.testing.assert_array_equal(cmd["gravity_correction_nm"],study.corrected.correction(plant,model,start_q))
                np.testing.assert_array_equal(cmd["applied_nm"],np.clip(cmd["requested_nm"],-4.,4.))
        state = study.control16.terminal(leg,state,ticks)
    assert state == data["terminal"]
