"""Compare static gravity at task-target IK and compensated command endpoint postures."""
import json
import numpy as np
from scipy.spatial.transform import Rotation

from . import embodiment_riser_peak_gravity as peak
from . import embodiment_transfer_commands as cmds

PARENT="embodiment-riser-peak-gravity-v1.json"
PARENT_SHA="58e3e298d8e95ffdffa66f6ba32b8e0bf00669123d05fe82e1ef079546f15ce8"


def pose_error(transform,target,rotation):
    return dict(position_m=float(np.linalg.norm(transform[:3,3]-target)),
                orientation_rad=float(Rotation.from_matrix(rotation.T@transform[:3,:3]).magnitude()))


def study():
    old=peak.ref.frozen(PARENT,PARENT_SHA)
    original=peak.ref.frozen(peak.PARENT,old["source_sha256"][peak.PARENT])
    manifest,protocol=cmds.qualification.assets()
    task,=(t for t in manifest["tasks"] if t["task_sha256"]==old["task_sha256"])
    qualify=peak.ref.frozen(cmds.QUAL,cmds.QUAL_SHA)
    path,=(p for p in qualify["tasks"] if p["task_sha256"]==task["task_sha256"])
    runner=peak.slower.runner
    archive=peak.ref.frozen(runner.COMMANDS,runner.COMMANDS_SHA)
    station,=(p for p in archive["stations"] if p["task_sha256"]==task["task_sha256"])
    _,design,arm=next(t for t in cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=qualify["reference_candidate_sha256"] or not path["kinematic_pass"] or station["command"]["status"]!="pass":
        raise ValueError("Frozen arm or command mismatch")
    dims=(*protocol["embodiment"]["forearm_outer_width_height_mm"],original["condition"]["physical_wall_mm"])
    physical=peak.beam.section_arm(arm,dims)
    limits=protocol["qualification"]
    mesh=peak.ref.frozen("embodiment-fixture-beam-convergence-v1.json",peak.BEAM_SHA)
    ga=mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]
    com=old["payload_com_tool_m"]
    rows=[]
    for name,i in (("start",0),("finish",-1)):
        target=np.asarray(task[name]["position_m"])
        rotation=Rotation.from_euler("xyz",task[name]["extrinsic_xyz_deg"],degrees=True).as_matrix()
        if (not np.allclose(target,path["reference"][i]["position_base_m"],rtol=0,atol=1e-14) or
            not np.allclose(rotation,path["reference"][i]["rotation_base"],rtol=0,atol=1e-14)):
            raise ValueError("Task target differs from registered reference")
        nominal_mass=protocol["controller"]["nominal_payload_kg"]
        q=path["waypoints"][i]["q_rad"]
        displacement=cmds.sample(arm,q,cmds.knot(arm,q,nominal_mass,com))["linear_tool_displacement_base_m"]
        corrected=target-np.asarray(displacement)
        for label,knot,goal in (("task_target_ik",path["waypoints"][i],target),
                                ("compensated_command_ik",station["command"]["command_ik"][i],corrected)):
            q=knot["q_rad"]
            transform=peak.beam.forward_kinematics(physical,q).tool
            error=pose_error(transform,goal,rotation)
            if (not knot["solved"] or error["position_m"]>limits["ik_position_limit_m"] or
                error["orientation_rad"]>limits["ik_orientation_limit_rad"] or
                not np.isclose(error["position_m"],knot["position_error_m"],rtol=0,atol=1e-12)):
                raise ValueError("Endpoint FK failed to reproduce intended knot")
            state=dict(tick=0,time_s=0.,q_rad=q,velocity_rad_s=[0.]*arm.dof,acceleration_rad_s2=[0.]*arm.dof)
            response=peak.scenario(arm,dims,state,old["physical_payload_kg"],com,ga,old["support_nm_rad"],old["displacement_limit_m"])
            rows.append(dict(endpoint=name,posture=label,q_rad=q,fk_position_m=transform[:3,3].tolist(),
                             intended_position_m=goal.tolist(),task_position_m=target.tolist(),fk_error_to_intended=error,
                             fk_error_to_task=pose_error(transform,target,rotation),gravity=response))
    return dict(schema="daedalus.riser_endpoint_gravity.v1",use="exploratory_reuse",task_id=task["task_id"],task_sha256=task["task_sha256"],
                source_sha256={PARENT:PARENT_SHA,peak.PARENT:peak.PARENT_SHA,cmds.QUAL:cmds.QUAL_SHA,runner.COMMANDS:runner.COMMANDS_SHA,
                               "embodiment-fixture-beam-convergence-v1.json":peak.BEAM_SHA},
                section_mm=dims,physical_payload_kg=old["physical_payload_kg"],payload_com_tool_m=com,
                effective_support_nm_rad=old["support_nm_rad"],limit_m=old["displacement_limit_m"],cases=rows,
                scope="Four stationary postures from two prescribed full poses on a reused task. "
                      "The command correction uses its original nominal payload and reference section. "
                      "All gravity screens use the actual plant section and payload. Other IK branches are unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
