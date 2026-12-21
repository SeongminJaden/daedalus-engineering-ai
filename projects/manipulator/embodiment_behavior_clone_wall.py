"""Screen three forearm wall thicknesses at eight frozen simulated joint states."""
import json

from core.assembly import gravity_vector
from . import embodiment_behavior_clone_gravity as prior
from .embodiment_fixture_section_screen import section_arm

fb = prior.fb
SOURCE = "embodiment-behavior-clone-gravity-v1.json"
SOURCE_SHA = "02b6f933427339c0b7faf00fdae2480f1596fb63d0ce9594ea7ab7ff0c4cb9f6"


def study():
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    if (parent["split"]!="development" or parent["checkpoint_sha256"]!=fb.bc.CHECKPOINT_SHA or
            parent["source_sha256"]!=prior.SOURCES or parent["payload_kg"]!=0):
        raise ValueError("Unexpected frozen endpoint conditions")
    sources={name:fb.dynamics.load(name,digest) for name,digest in parent["source_sha256"].items()}
    sections={}
    rows=[]
    for old in parent["rows"]:
        original=parent["designs"][old["design_sha256"]]
        base=fb.bc._changed_forearm_length(fb.bc.build_arm(),original["forearm_change_m"])
        doc=sources[old["source"]]
        run=doc.get("short_runs",doc.get("runs"))[old["policy"]][1]
        if run["final_q_rad"]!=old.get("final_q_rad"):
            raise ValueError("Source pose changed")
        for t in (2,3,4):
            arm=section_arm(base,(50,70,t))
            variant=fb.bc._digest(arm.model_dump(mode="json"))
            link=arm.link("forearm")
            props=link.genome.section_properties()
            mass=link.mass_kg(parent["density_kg_m3"])
            sections[variant]=dict(source_design_sha256=old["design_sha256"],forearm_change_m=original["forearm_change_m"],
                material_id=link.genome.material_id,modulus_pa=original["modulus_pa"],wall_mm=t,section=link.genome.section.model_dump(mode="json"),area_m2=props.area_m2,
                second_moments_m4=[props.i_x_m4,props.i_y_m4],section_moduli_m3=[props.s_x_m3,props.s_y_m3],
                length_m=link.length_m,forearm_mass_kg=mass,forearm_weight_base_n=(mass*gravity_vector()).tolist(),
                mass_change_from_4mm_kg=mass-original["forearm_mass_kg"])
            result=prior.endpoint(arm,run,old["goal_base_m"])
            if t==4 and (variant!=old["design_sha256"] or mass!=original["forearm_mass_kg"] or
                         any(result[k]!=old[k] for k in result)):
                raise ValueError("4 mm baseline differs from frozen endpoint")
            rows.append(dict(task_id=old["task_id"],policy=old["policy"],source=old["source"],
                             original_design_sha256=old["design_sha256"],variant_sha256=variant,wall_mm=t,
                             goal_base_m=old["goal_base_m"],**result))
    summary=[]
    for variant in sections:
        assessed=[r for r in rows if r["variant_sha256"]==variant and r["status"]=="assessed"]
        entry=dict(variant_sha256=variant,assessed=len(assessed))
        for field in ("extreme_root_normal_stress_pa","gravity_shift_norm_m","corrected_error_m"):
            worst=max(assessed,key=lambda r:r[field],default=None)
            entry[field]=None if worst is None else dict(value=worst[field],task_id=worst["task_id"],policy=worst["policy"])
        summary.append(entry)
    return fb.bc.seal(dict(schema="daedalus.bc_fixed_pose_wall.v1",parent_file_sha256=SOURCE_SHA,
        checkpoint_sha256=parent["checkpoint_sha256"],source_sha256=parent["source_sha256"],split="development",
        density_kg_m3=parent["density_kg_m3"],payload_kg=parent["payload_kg"],gravity_base_m_s2=parent["gravity_base_m_s2"],
        sections=sections,rows=rows,summary=summary,scope="Fixed 384 Hz final joint states from the 4 mm rigid arms. "
        "Only the forearm gauge changes. Uniform self-weight and section stiffness are recomputed; distal bodies "
        "follow the clamped beam end translation and rotation. No dynamic re-simulation, stress allowable, "
        "joint compliance, axial extension, torsion or hardware verification."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
