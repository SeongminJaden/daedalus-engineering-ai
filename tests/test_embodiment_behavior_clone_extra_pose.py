import json
from pathlib import Path
import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_extra_pose as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-extra-pose-v1.json").read_text())


def test_ranking_preserves_negative_results_and_route_costs():
    j=model.study()
    assert j==archive()
    assert [c["tick"] for c in j["candidates"]]==[96,12,84,60,24,48]
    assert [c["added_motion_updates"] for c in j["candidates"]]==[0,11,11,29,20,31]
    assert [c["tick"] for c in j["candidates"] if c["pareto"]]==[96]
    assert all(not c["rejects_all"] for c in j["candidates"])
    for c in j["candidates"]:
        assert all(c["cases"][wall+"_pose_dependent"]["status"]=="overlap" for wall in ("2mm","3mm"))


def test_all_four_pairs_forward_replay_and_subthreshold_noise():
    env=model.box.shared.uncertainty.angles.PAIR.envelope
    prior=env.fb.dynamics.load(*model.SOURCE)
    poses=env.fb.dynamics.load(*model.box.shared.uncertainty.angles.PAIR.SOURCES["poses"])["poses"]
    original=env.access.loaded.model.source.matched.inputs()[-2]
    for c in archive()["candidates"]:
        q=np.array(poses[str(c["tick"])]["q_rad"])
        for key,case in c["cases"].items():
            wall,mode=key.split("_",1)
            models=prior["cases"][wall][mode]["models"]
            torques=[]
            for load,b in zip(models,case["replay_offsets_rad"],strict=True):
                arm=env.access.tare.beam.section_arm(original,(50,70,load["wall_mm"]))
                pose=q+b
                assert arm.within_limits(pose,tol=0)
                assert max(abs(np.rad2deg(b)))<=case["radius_deg"]+1e-12
                if mode=="fixed":
                    assert b==load["true_minus_reported_rad"]
                fk=forward_kinematics(arm,pose)
                jac=position_jacobian(arm,pose,point_world=fk.tool_position()+fk.tool[:3,:3]@load["center_tool_m"])
                torques.append((joint_torques(arm,pose,env.access.loaded.model.source.DENSITY)-jac.T@(load["mass_kg"]*gravity_vector()))[1:3])
            gap=max(abs(torques[0]-torques[1]))
            assert abs(gap-case["upper_nm"])<1e-12 and case["lower_nm"]<=gap+1e-12
            if case["status"]=="rejected":
                assert case["lower_nm"]>.002
            else:
                assert case["status"]=="overlap" and gap<=.002
