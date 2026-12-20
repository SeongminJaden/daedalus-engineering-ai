"""Combine heavy-arm rigid hold tracking error with one-way tool deformation in base coordinates."""
import json
import numpy as np

from .embodiment_fixture_section_screen import section_arm, loads,response,tip_response,propagate,forward_kinematics,get_material,BEAM_SHA
from .embodiment_fixture_section_tracking import CELL,ref

TRACE_SHA="fd7cb241b276cf36aadea39d308fe32cb430904dc547e700f6c6d7ee78dda4e5"


def score(rotation,local,rigid):
    moved=rotation@local
    combined=rigid+moved
    return dict(structural_base_m=moved.tolist(),combined_residual_base_m=combined.tolist(),
                combined_norm_m=float(np.linalg.norm(combined)),change_in_norm_m=float(np.linalg.norm(combined)-np.linalg.norm(rigid)))


def study():
    d=ref.frozen("embodiment-fixture-section-trace-v1.json",TRACE_SHA)
    old=ref.frozen("embodiment-fixture-section-estimator-v1.json",d["source_sha256"])
    mesh=ref.frozen("embodiment-fixture-beam-convergence-v1.json",BEAM_SHA)
    arm,task,_=ref.inputs(CELL[1],CELL[0])
    if d["task_sha256"]!=task["task_sha256"]:
        raise ValueError("Unexpected task")
    arm=section_arm(arm,d["section_mm"])
    spec=ref.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    com=spec["controller"]["known_payload_center_tool_m"]
    target=np.array(ref.waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],1)[-1]["position_base_m"])
    link=arm.link("forearm")
    prop=link.genome.section_properties()
    e=get_material(link.genome.material_id).axial_modulus_pa()
    ei=(e*prop.i_y_m4,e*prop.i_x_m4)
    ga=mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]*prop.area_m2
    samples=[]
    for s in d["states"][384:]:
        q,v,a=(np.array(s[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        load=loads(arm,q,v,a,d["physical_payload_kg"],com)
        end,root,m=response(link.length_m,*ei,ga,load)
        slope,_=tip_response(link.length_m,*ei,load)
        fk=forward_kinematics(arm,q)
        frame=fk.link_transforms["forearm"]
        rot=frame[:3,:3]
        lever=rot.T@(fk.tool[:3,3]-frame[:3,3])-np.array([link.length_m,0.,0.])
        static,coef,_,_=propagate(end,root,slope,m,lever)
        rigid=fk.tool[:3,3]-target
        row=dict(tick=s["tick"],time_s=s["time_s"],rigid_residual_base_m=rigid.tolist(),rigid_norm_m=float(np.linalg.norm(rigid)))
        for label,k in (("specified_support",d["specified_support_nm_rad"]),("sized_support",d["tracked"]["minimum_nm_rad"])):
            row[label]=score(rot,static+coef/k,rigid)
        samples.append(row)
    if not np.allclose(samples[0]["rigid_residual_base_m"],old["run"]["at_2s"]["position_base_m"],rtol=0,atol=1e-14):
        raise ValueError("Hold entry differs from archived rigid score")
    limit=spec["scoring"]["hold_position_limit_m"]
    stride,remainder=divmod(spec["controller"]["plant_rk4_hz"],spec["scoring"]["rate_hz"])
    if remainder or stride!=4:
        raise ValueError("Unexpected plant and scoring clocks")
    matched=samples[::stride]
    stats={}
    for label in ("specified_support","sized_support"):
        stats[label]=dict(rigid_rms_m=float(np.sqrt(np.mean([s["rigid_norm_m"]**2 for s in matched]))),
                         combined_rms_m=float(np.sqrt(np.mean([s[label]["combined_norm_m"]**2 for s in matched]))),
                         position_passes_changed=sum((s["rigid_norm_m"]<=limit)!=(s[label]["combined_norm_m"]<=limit) for s in matched),
                         largest_abs_change_tick=max(matched,key=lambda s:abs(s[label]["change_in_norm_m"]))["tick"])
    return dict(schema="daedalus.fixture_section_residual.v1",source_sha256=TRACE_SHA,task_sha256=d["task_sha256"],
                tool_target_base_m=target.tolist(),specified_support_nm_rad=d["specified_support_nm_rad"],
                sized_support_nm_rad=d["tracked"]["minimum_nm_rad"],samples=samples,matched_score_count=len(matched),
                comparison_48hz=stats,rigid_at_4s=old["run"]["at_4s"],scope="Rigid actual minus target plus "
                "first-order structural displacement at each 192 Hz hold substep start. Matched 48 Hz position scores "
                "span [2,4) s; the 4 s endpoint has only a rigid score. No flexible speed, orientation, dwell "
                "qualification or feedback effects inferred.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
