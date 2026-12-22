import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_development_pareto_feedback as model


def test_paired_states_inputs_limits_and_tracking():
    math=model.prior.prior.model
    source=model.prior.prior.geom.task.postures.prior.load(*model.prior.payload.basis.SOURCE)
    data=json.loads((math.DATA/"embodiment-development-pareto-feedback-v1.json").read_text())
    assert data.pop("content_sha256")==math._digest(data)
    assert [c["wall_mm"] for c in data["cases"]]==[2,3,4]
    for c in data["cases"]:
        arm=model.prior.replay.screen.section_arm(math._changed_forearm_length(math.build_arm(),-.02),(50,70,c["wall_mm"]))
        ref=next(x["rollout"] for x in source["cases"] if x["design_sha256"]==c["design_sha256"])
        assert c["reference_sha256"]==math._digest(ref)
        assert data["common_reference_sha256"]==math._digest([[r[k] for k in model.FIELDS] for r in ref])
        for run in c["runs"]:
            assert run["plant_payload_kg"]==run["controller_payload_kg"]==.25
            assert run["rows"][0]["q_rad"]==ref[0]["q_rad"] and run["rows"][0]["v_rad_s"]==[0.]*6
            for r in run["rows"]:
                err=np.linalg.norm(forward_kinematics(arm,r["q_rad"]).tool_position()-ref[r["step"]]["target_m"])
                assert err==r["target_error_m"]
                if r["command"]:
                    np.testing.assert_array_equal(r["command"]["applied_nm"],np.clip(r["command"]["requested_nm"],-10,10))
            assert run["pass_ticks"]==sum(r["target_error_m"]<=.005 for r in run["rows"])
