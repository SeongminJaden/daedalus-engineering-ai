"""One-way forearm gravity correction at eight completed development endpoints."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics, gravity_vector
from core.materials import get_material
from . import embodiment_behavior_clone_origin_short as matrix
from . import embodiment_fixture_gravity as gravity
from . import embodiment_fixture_tcp as tcp

fb = matrix.fb
LAST = "embodiment-behavior-clone-origin-short-v1.json"
LAST_SHA = "0025e1246ccb1e533d4ceed92caa43ed8d827999ed22b1a9aad940bfdf97116e"
SOURCES = {
    matrix.prior.SOURCE: matrix.prior.SOURCE_SHA, matrix.SHORT: matrix.SHORT_SHA,
    matrix.ORIGIN: matrix.ORIGIN_SHA, LAST: LAST_SHA,
}


def endpoint(arm, run, goal):
    if run["plant_dt_s"] != 1/384:
        raise ValueError("Expected archived 384 Hz plant")
    if run["final_q_rad"] is None:
        return dict(status="missing_final_state", rigid_passes=run["passes"])
    q = run["final_q_rad"]
    tool = forward_kinematics(arm,q).tool_position()
    residual = tool-goal
    rigid = float(np.linalg.norm(residual))
    if not math.isclose(rigid,run["endpoint_goal_error_m"],rel_tol=0.,abs_tol=1e-12):
        raise ValueError("Reconstructed endpoint disagrees with archived distance")
    load = gravity.knot(arm,q,0.,[0.,0.,0.])
    bend = tcp.sample(arm,q,load)
    shift = np.array(bend["finite_tool_displacement_base_m"])
    corrected = residual+shift
    distance = float(np.linalg.norm(corrected))
    return dict(status="assessed",rigid_passes=run["passes"],final_q_rad=q,
                rigid_residual_base_m=residual.tolist(),rigid_error_m=rigid,
                gravity_shift_base_m=shift.tolist(),gravity_shift_norm_m=float(np.linalg.norm(shift)),
                corrected_residual_base_m=corrected.tolist(),corrected_error_m=distance,
                distance_change_m=distance-rigid,root_normal_min_pa=load["minimum_signed_corner_pa"],
                root_normal_max_pa=load["maximum_signed_corner_pa"],
                extreme_root_normal_stress_pa=load["extreme_root_normal_stress_pa"],
                wrench_check_error_nm=load["verification_error_nm"],
                finite_vs_linear_tool_error_m=bend["linear_vs_finite_error_m"])


def study():
    goals={t["task_id"]:t["xyz_m"][-1] for t in fb.bc.tasks("development")}
    rows=[]
    designs={}
    for name,digest in SOURCES.items():
        doc=fb.dynamics.load(name,digest)
        goal=goals[doc["task_id"]]
        short=name in (matrix.SHORT,LAST)
        arm=fb.bc._changed_forearm_length(fb.bc.build_arm(),-.02 if short else 0.)
        design=fb.bc._digest(arm.model_dump(mode="json"))
        if doc["split"]!="development" or doc["checkpoint_sha256"]!=fb.bc.CHECKPOINT_SHA or design!=doc.get("short_design_sha256",doc.get("design_sha256")):
            raise ValueError("Source design, split or checkpoint differs")
        link=arm.link("forearm")
        designs[design]=dict(forearm_change_m=-.02 if short else 0.,length_m=link.length_m,
                             section=link.genome.section.model_dump(mode="json"),material_id=link.genome.material_id,
                             modulus_pa=get_material(link.genome.material_id).axial_modulus_pa(),
                             forearm_mass_kg=link.mass_kg(gravity.DENSITY))
        for policy,runs in doc.get("short_runs",doc.get("runs")).items():
            rows.append(dict(source=name,task_id=doc["task_id"],design_sha256=design,policy=policy,
                             goal_base_m=goal,**endpoint(arm,runs[1],goal)))
    if len({(r["task_id"],r["design_sha256"],r["policy"]) for r in rows})!=8:
        raise ValueError("Incomplete endpoint roster")
    comparisons=[]
    for task_id in goals:
        for policy in ("teacher","learned"):
            cells={designs[r["design_sha256"]]["forearm_change_m"]:r for r in rows
                   if r["task_id"]==task_id and r["policy"]==policy}
            assessed=all(r["status"]=="assessed" for r in cells.values())
            comparisons.append(dict(task_id=task_id,policy=policy,assessed=assessed,
                                    short_minus_reference_m={key:cells[-.02][key]-cells[0.][key] for key in
                                    ("rigid_error_m","corrected_error_m","gravity_shift_norm_m")} if assessed else None))
    return fb.bc.seal(dict(schema="daedalus.bc_endpoint_gravity.v1",source_sha256=SOURCES,
        checkpoint_sha256=fb.bc.CHECKPOINT_SHA,split="development",gravity_base_m_s2=gravity_vector().tolist(),
        density_kg_m3=gravity.DENSITY,payload_kg=0.,designs=designs,rows=rows,comparisons=comparisons,
        scope="Gravity only at final rigid joint coordinates. Clamped hollow forearm with uniform self-weight "
              "and distal rigid-link weights at their centers. Local X is axial. Linear elastic beam bending "
              "translates and rotates the distal frame; the rigid tool lever follows it. Root normal stress "
              "includes axial load and biaxial bending. No axial extension, torsion, joint compliance, inertial "
              "loading, feedback response to bending, stress allowable or hardware validation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
