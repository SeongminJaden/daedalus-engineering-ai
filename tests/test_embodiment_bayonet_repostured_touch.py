import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_repostured_touch as study


def test_reproduction_and_achieved_handoff():
    result = study.audit()
    assert (json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    d = study.source.radial.previous.pinned(study.transition.ARCHIVE,study.SHA)
    case = result["case"]
    s = case["state"]
    assert s == study.parent.prefix.state(d["hold"]["run"]["trace"][-1])
    assert s["q_rad"] != d["target_q_rad"]
    arm = study.source.transfer.wall.section_arm(study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02),(40,80,3.5))
    q,v = np.array(s["q_rad"]), np.array(s["qd_rad_s"])
    y = lambda a: forward_kinematics(arm,a).tool_position()[1]
    assert case["contact"]["initial_signed_depth_m"] == pytest.approx(y(q)-.183)
    assert case["contact"]["initial_normal_speed_m_s"] == pytest.approx((y(q+v*1e-5)-y(q-v*1e-5))/2e-5,abs=1e-10)


def test_failed_gates_and_discontinuous_state():
    d=study.source.radial.previous.pinned(study.transition.ARCHIVE,study.SHA)
    d["hold"]["run"]["checks"]["terminal_speed"]=False
    assert study.release(d) is None
    d["hold"]["run"]["checks"]["terminal_speed"]=True
    d["handoff"]["state"]["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError, match="Discontinuous"):
        study.release(d)


def test_each_raw_and_limited_request_with_joint_and_force_witnesses():
    c=json.loads(study.ARCHIVE.read_bytes())["case"]
    for name,case in c["conditions"].items():
        run=case["run"]
        assert not case["prior_raw_task_pass"]
        assert run["raw_task_and_torque_pass"] == (name=="nominal")
        assert run["governed_task_and_torque_pass"] and not run["tripped"]
        u=np.array([r["command_n"] for r in run["samples"][:-1]])
        torques=np.array(c["contact"]["gravity_holding_nm"])+np.outer(u,c["contact"]["normal_jacobian"])
        assert np.max(abs(torques),axis=0) == pytest.approx(run["peak_joint_torques_nm"])
        assert np.max(abs(torques)) <= c["cap_nm"]
        assert run["samples"][0]["position_m"] == c["contact"]["initial_signed_depth_m"]
        assert max(abs(r["force_n"]-run["torque_limited_target_n"]) for r in run["samples"][-51:]) <= .03
