import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_commissioning_dynamics as study


def test_source_identity_and_reference_clocks():
    r=json.loads(study.ARCHIVE.read_bytes())
    prior=json.loads(study.task.ARCHIVE.read_bytes())
    for f,s in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==s
    for name,case in r["cases"].items():
        assert case["target_q_rad"]==prior["cases"][name]["initial_q_rad"]
        assert case["design_sha256"]==prior["cases"][name]["properties"]["design_sha256"]
        assert [s["ticks"] for s in case["runs"]]==[16,32,64]
        for run in case["runs"]:
            assert run["initial"]["q_rad"]==case["start_q_rad"] and run["initial"]["qd_rad_s"]==[0.]*6
            assert run["deadline_s"]==run["ticks"]/32
            if run["stop"] is None:
                assert run["terminal"]["tick"]==run["ticks"] and run["sample_count"]==run["ticks"]+1
                assert run["terminal"]["reference_q_rad"]==pytest.approx(case["target_q_rad"],abs=1e-14)
            assert run["handoff_eligible"]==all(x is True for x in run["checks"].values())


def test_independent_terminal_fk_and_handoff_screens():
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,case in r["cases"].items():
        arm=study.task.wall.parent.bc._changed_forearm_length(study.task.wall.parent.bc.build_arm(),-.02 if name=="short" else 0.)
        arm=study.task.wall.section_arm(arm,(40,80,3.5))
        for run in case["runs"]:
            last=run["terminal"]
            xyz=forward_kinematics(arm,last["q_rad"]).tool_position()
            assert math.dist(xyz,case["target_tcp_m"])==pytest.approx(last["task_error_m"],abs=1e-12)
            speed=max(map(abs,last["qd_rad_s"]))
            error=max(abs(np.subtract(last["q_rad"],case["target_q_rad"])))
            assert run["terminal_peak_speed_rad_s"]==speed and run["terminal_joint_error_rad"]==error
            assert run["checks"]["terminal_speed"]==(run["checks"]["deadline"] and speed<=.05)
            assert run["checks"]["terminal_joint"]==(run["checks"]["deadline"] and error<=.005)
            assert run["peak_applied_nm"]<=4.
            assert run["checks"]["unclipped"]==(run["clip_count"]==0)


def test_quintic_reference_digest_and_start_holding_torque():
    result=json.loads(study.ARCHIVE.read_bytes())
    for name,case in result["cases"].items():
        arm=study.task.wall.parent.bc._changed_forearm_length(study.task.wall.parent.bc.build_arm(),-.02 if name=="short" else 0.)
        arm=study.task.wall.section_arm(arm,(40,80,3.5))
        q=np.array(case["start_q_rad"])
        zero=np.zeros(6)
        expected=study.task.prior.physics.loaded.payload.torque(arm,q,zero,zero,result["payload_kg"])
        for run in case["runs"]:
            np.testing.assert_allclose(run["initial"]["command"]["requested_nm"],expected,atol=1e-12,rtol=0)
            n=run["ticks"]
            references=[dict(time_s=i/32,reference_q_rad=study.task.prior.physics.loaded.reference(
                [case["start_q_rad"],case["target_q_rad"]],[n],i)[0].tolist()) for i in range(n+1)]
            assert study.task.wall.parent.bc._digest(references)==run["reference_sha256"]
            for i in (0,n//2,n):
                t=i/n
                expected_q=q+(10*t**3-15*t**4+6*t**5)*(np.array(case["target_q_rad"])-q)
                np.testing.assert_allclose(references[i]["reference_q_rad"],expected_q,rtol=0,atol=1e-14)
