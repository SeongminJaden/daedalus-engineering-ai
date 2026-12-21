"""Matched and stale yaw-inertia control on the stock-aligned short arm."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np

from core.assembly import forward_kinematics
from physics.dynamics.equations import coriolis_matrix, gravity_torques, mass_matrix
from . import embodiment_behavior_clone_base_alignment as source
from . import embodiment_behavior_clone_calibration_replay as clean
from . import embodiment_behavior_clone_pose_support as support

fb = clean.fb
ARCHIVE = "embodiment-behavior-clone-base-alignment-v1.json"
SHA = "47bb05cd882e43e7cf2cbcd5bbb0cd4bcdf55b7f25bb21ac1a7a4d84c77bad00"


def yaw_delta(link, density):
    # Integrate x²+z² directly for each solid box about the joint's Y axis.
    # In the X stock the axial distance runs from 0 to L; in Y it is radial width only.
    sec = link.genome.section
    w,h,t,L = sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,link.length_m
    def difference(w,h):
        mass = w*h*L*density
        return mass*(h*h/12-L*L/3)
    return difference(w,h)-difference(w-2*t,h-2*t)


def acceleration(arm, q, v, tau, density, *, delta):
    matrix = mass_matrix(arm,q,density)
    matrix[0,0] += delta
    bias = coriolis_matrix(arm,q,v,density)@v + gravity_torques(arm,q,density)
    return np.linalg.solve(matrix,tau-bias)


def torque(arm, q, v, a, gravity_model, *, delta):
    result = fb.requested_torque(arm,q,v,a,gravity_model)
    result[0] += delta*a[0]
    return result


def run(matched):
    src = fb.dynamics.load(ARCHIVE,SHA)
    control = fb.dynamics.load(clean.CONTROL,clean.CONTROL_SHA)
    _,_,pair,goal,_,arm,key = source.matched.inputs()
    knots = pair["policies"][clean.POLICY]["knots"]
    digest = fb.bc._digest([pair["design_sha256"],pair["task_id"],clean.POLICY,knots])
    if (key != src["plant_sha256"] or key != control["variant_sha256"] or
            digest != control["source_trajectory_sha256"][clean.POLICY] or pair["task_id"] != src["task_id"]):
        raise ValueError("Changed alignment, plant or reference")
    delta = yaw_delta(arm.link("base_column"),source.DENSITY)
    old, new = [src["cases"][s]["base_yaw_inertia_kg_m2"] for s in ("original","aligned")]
    if not np.isclose(delta,new-old,atol=1e-14,rtol=0):
        raise ValueError("Independent hollow stock inertia differs")
    q = np.array([k["q_rad"] for k in knots])
    # The reference and feedback use joint/base coordinates. A common world
    # translation cancels in Cartesian errors and joint-space dynamics.
    runs = []
    for steps in (4,8):
        row = fb.simulate(arm,q,goal,steps,integrator="explicit_midpoint",
            plant_acceleration=partial(acceleration,delta=delta),
            controller_torque=partial(torque,delta=delta) if matched else None)
        final = row["final_q_rad"]
        row["world_endpoint"] = None if final is None else support.target_scores(
            forward_kinematics(arm,final).tool_position(),np.asarray(goal))
        runs.append(row)
    return runs


def study():
    control = fb.dynamics.load(clean.CONTROL,clean.CONTROL_SHA)
    _,_,_,goal,_,arm,_ = source.matched.inputs()
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = dict(zip(("aligned_matched","aligned_stale"),pool.map(run,(True,False)),strict=True))
    results["original_control"] = control["cases"][clean.POLICY]["runs"]
    comparisons = {}
    for label,rows in results.items():
        metrics = []
        for trial,base in zip(rows,results["original_control"],strict=True):
            fields = ("endpoint_goal_error_m","tracking_rms_m","requested_margin_nm")
            metrics.append({k:None if trial[k] is None or base[k] is None else trial[k]-base[k] for k in fields})
        e0,e1 = [r["endpoint_goal_error_m"] for r in rows]
        change = None if e0 is None or e1 is None else (e1-e0)*1e6
        comparisons[label] = dict(minus_original=metrics,endpoint_refinement_change_um=change,
                                  within_2um=None if change is None else abs(change)<=2)
    return fb.bc.seal(dict(schema="daedalus.bc_base_replay.v1", alignment_sha256=SHA,
        original_control_sha256=clean.CONTROL_SHA, trajectory_sha256=control["source_trajectory_sha256"][clean.POLICY],
        split="development", task_id=control["task_id"], policy=clean.POLICY, base_lift_m=support.LIFT_M,
        translated_goal_m=(np.asarray(goal)+[0.,support.LIFT_M,0.]).tolist(),
        independent_yaw_delta_kg_m2=yaw_delta(arm.link("base_column"),source.DENSITY), cases=results,
        comparisons=comparisons, scope="Known-state, unloaded rigid replay at 48 Hz control and 192/384 Hz explicit "
        "midpoint plant steps. The root link rotates only about vertical Y. Its yaw inertia change is constant, "
        "and its own gravity torque remains zero, so velocity and gravity biases are unchanged. Original control "
        "reused by digest. Cartesian goal translates with base; no fixed-world IK, contacts or hardware validation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
