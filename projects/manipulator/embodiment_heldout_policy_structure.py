"""Frozen accepted bench-transfer poses, three wall thicknesses and a static TCP load."""
import json
import math
from core.assembly import forward_kinematics
from core.materials import get_material
from . import embodiment_heldout_policy_retarget as retarget
from .embodiment_fixture_gravity import knot, DENSITY
from .embodiment_fixture_section_screen import section_arm

SOURCE = ("embodiment-heldout-policy-retarget-v1.json",
          "8f19981260af151fc2bf06a6d1ec8fbc66273a8572be1c09f5bfbff35201178e")
PAYLOAD = .25


def study():
    bc = retarget.bc
    source = retarget.frozen.load(*SOURCE)
    if source["split"]!="held_out" or "static_evaluation" not in source["permitted_use"]:
        raise ValueError("Unexpected source split or permission")
    cases=[]
    for case in source["cases"]:
        base=bc._changed_forearm_length(bc.build_arm(),case["forearm_change_m"])
        if bc._digest(base.model_dump(mode="json"))!=case["design_sha256"]:
            raise ValueError("Changed parent arm")
        for wall in (2,3,4):
            arm=section_arm(base,(50,70,wall))
            design=bc._digest(arm.model_dump(mode="json"))
            link=arm.link("forearm")
            if wall==4 and design!=case["design_sha256"]:
                raise ValueError("Original section differs from 4 mm control")
            rows=[]
            for name,policy in case["policies"].items():
                for src in policy["samples"]:
                    ik=src["ik"]
                    q=ik["retarget_q_rad"]
                    result=None
                    if ik["success"]:
                        if not src["passes"] or math.dist(forward_kinematics(arm,q).tool_position(),src["candidate_fk_m"])>1e-12:
                            raise ValueError("Unmatched held-out pose or goal")
                        result=knot(arm,q,PAYLOAD,[0.,0.,0.])
                    rows.append(dict(policy=name,sample=src["sample"],time_label_s=src["time_label_s"],pair_id=src["pair_id"],
                                     parent_row_sha256=bc._digest(src),pose_sha256=bc._digest(q),q_rad=q,
                                     ik_status=ik["position_status"],accepted=ik["success"],goal_error_m=src["goal_error_m"],
                                     static_response=result))
            peaks={}
            for metric in ("extreme_root_normal_stress_pa","tip_transverse_deflection_m"):
                rows_with_load=[r for r in rows if r["static_response"] is not None]
                if rows_with_load:
                    worst=max(rows_with_load,key=lambda r:r["static_response"][metric])
                    peaks[metric]=dict(value=worst["static_response"][metric],policy=worst["policy"],
                                       sample=worst["sample"],pose_sha256=worst["pose_sha256"])
                else:
                    peaks[metric]=None
            cases.append(dict(source_design_sha256=case["design_sha256"],design_sha256=design,
                              length_m=link.length_m,wall_mm=wall,section=link.genome.section.model_dump(mode="json"),
                              mass_kg=link.mass_kg(DENSITY),material_id=link.genome.material_id,
                              modulus_pa=get_material(link.genome.material_id).axial_modulus_pa(),rows=rows,peaks=peaks))
    keys=("demo_id","split","trajectory_group_id","demo_file_sha256","demo_content_sha256","teacher_content_sha256",
          "checkpoint_content_sha256","permitted_use","provenance")
    return dict(schema="daedalus.heldout_static_policy_structure.v1",source_sha256=SOURCE[1],**{k:source[k] for k in keys},
                payload_kg=PAYLOAD,payload_com_tool_m=[0.,0.,0.],density_kg_m3=DENSITY,cases=cases,
                scope="Static clamped linear forearm cantilever, local X along length. Distributed tube self-weight, "
                      "downstream modeled rigid-link weights at their CoMs and TCP point weight. Peak absolute root "
                      "normal stress includes axial and biaxial bending; reported deflection is transverse at the "
                      "forearm free end. Exact accepted 4 mm IK poses reused across walls; rejected poses unassessed. "
                      "No allowables, loaded pose prediction, dynamics, shear, local buckling or structural qualification.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
