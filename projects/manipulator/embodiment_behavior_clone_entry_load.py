"""Static forearm stress and tool bending at six archived access entry postures."""
import json
import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques
from core.materials import get_material
from . import embodiment_behavior_clone_access_split as split
from . import embodiment_behavior_clone_payload_calibration as calibration
from . import embodiment_behavior_clone_gravity as beam
from .embodiment_fixture_section_screen import section_arm

SOURCE = "embodiment-behavior-clone-access-split-v1.json"
SOURCE_SHA = "f159b7eee88d225fe82ec282746d706e68d4a4a471e3125ed01f76794ac05b20"
fb = split.fb
RHO = beam.gravity.DENSITY


def evaluate(arm,q,payload):
    load = beam.gravity.knot(arm,q,payload,[0.,0.,0.])
    bend = beam.tcp.sample(arm,q,load)
    shift = np.array(bend["finite_tool_displacement_base_m"])
    torque = joint_torques(arm,q,RHO,tip_force_n=payload*gravity_vector())
    index = int(np.argmax(abs(torque)))
    return dict(payload_kg=payload,root_corner_stress_range_pa=[load["minimum_signed_corner_pa"],load["maximum_signed_corner_pa"]],
                peak_root_normal_stress_pa=load["extreme_root_normal_stress_pa"],
                forearm_tip_deflection_m=load["tip_transverse_deflection_m"],
                tcp_displacement_world_m=shift.tolist(),tcp_displacement_norm_m=float(np.linalg.norm(shift)),
                signed_holding_nm=torque.tolist(),limiting_joint=arm.actuated_joints()[index].name,
                joint_headroom_nm=10.-float(abs(torque[index])),wrench_check_error_nm=load["verification_error_nm"])


def study():
    intermediate=fb.dynamics.load(SOURCE,SOURCE_SHA)
    matched=fb.dynamics.load(split.SOURCE,split.SOURCE_SHA)
    if intermediate["source_sha256"]!=split.SOURCE_SHA or intermediate["control_hz"]!=matched["controller_hz"]:
        raise ValueError("Mismatched access protocols")
    _,_,pair,_,_,actual,plant_key=split.model.source.matched.inputs()
    arms={wall:section_arm(actual,(50,70,wall)) for wall in (4,3,2)}
    if fb.bc._digest(arms[3].model_dump(mode="json"))!=plant_key:
        raise ValueError("Archived replay wall changed")
    sections={}
    for wall,arm in arms.items():
        link=arm.link("forearm")
        sections[str(wall)]=dict(wall_mm=wall,geometry=link.genome.section.model_dump(mode="json"),
            forearm_mass_kg=link.mass_kg(RHO),length_m=link.length_m,material_id=link.genome.material_id,
            modulus_pa=get_material(link.genome.material_id).axial_modulus_pa(),
            arm_sha256=fb.bc._digest(arm.model_dump(mode="json")))
    rows=[]
    for hz in ("192","384"):
        prior=matched["rates_hz"][hz]
        middle=intermediate["rates_hz"][hz]
        entries=(("96+40",prior["settled_entry"]),("116+20",middle["entry"]),("136+0",prior["entry"]))
        if middle["initial_state_sha256"]!=prior["initial_state_sha256"]:
            raise ValueError("Start identity mismatch")
        for schedule,entry in entries:
            q=entry["q_rad"]
            pose=forward_kinematics(actual,q).tool.copy()
            pose[1,3]+=split.replay.clearance.support.LIFT_M
            if not np.allclose(pose,entry["world_tcp_transform"],atol=1e-12,rtol=0):
                raise ValueError("Archived raised-world entry transform differs")
            for wall,arm in arms.items():
                rows.append(dict(plant_hz=int(hz),schedule=schedule,wall_mm=wall,source_pose_sha256=fb.bc._digest(q),
                    unloaded=evaluate(arm,q,0.),loaded=evaluate(arm,q,calibration.PAYLOAD_KG)))
    summary={}
    for wall in arms:
        subset=[r for r in rows if r["wall_mm"]==wall]
        metrics={}
        for field in ("peak_root_normal_stress_pa","forearm_tip_deflection_m","tcp_displacement_norm_m","joint_headroom_nm"):
            picker=min if field=="joint_headroom_nm" else max
            worst=picker(subset,key=lambda r:r["loaded"][field])
            metrics[field]=dict(value=worst["loaded"][field],schedule=worst["schedule"],plant_hz=worst["plant_hz"])
        summary[str(wall)]=metrics
    return fb.bc.seal(dict(schema="daedalus.bc_entry_load.v1",source_sha256=SOURCE_SHA,matched_sha256=split.SOURCE_SHA,
        task_id=pair["task_id"],split="development",replay_wall_mm=3,original_reference_wall_mm=4,thinned_wall_mm=2,
        payload_kg=calibration.PAYLOAD_KG,payload_com_tool_m=[0.,0.,0.],density_kg_m3=RHO,
        gravity_world_m_s2=gravity_vector().tolist(),sections=sections,rows=rows,loaded_worst=summary,
        scope="Six entry configurations were obtained from unloaded feedback. Assume each is held stationary "
              "with a point payload at the TCP. Include forearm distributed weight and distal rigid-link "
              "weights. Uniform tube is clamped at the elbow; signed axial plus biaxial root stress and "
              "transverse end bending/slope propagate one way to the tool. Upstream aligned yaw base does "
              "not load the forearm and its own vertical yaw gravity torque is zero. No strength allowable, "
              "torsion, joint compliance, loaded dynamics, feedback adaptation or hardware test."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
