"""Reconstruct archived shelf states and sample instantaneous forearm beam response."""
from concurrent.futures import ProcessPoolExecutor
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from . import embodiment_cartesian_shelf_slowing as slowing
from . import embodiment_development_task_structure as structure

base = slowing.base
SOURCE = ("embodiment-cartesian-shelf-slowing-v1.json",
          "7de3bfdd56134c1b139126a9c978d567f63e114d4f42488ac10a1d12ebff4661")


def section(arm):
    link = arm.link("forearm")
    props = link.genome.section_properties()
    modulus = get_material(link.genome.material_id).axial_modulus_pa()
    return dict(length_m=link.length_m,section=link.genome.section.model_dump(mode="json"),
                material_id=link.genome.material_id,modulus_pa=modulus,mass_kg=link.mass_kg(2700.),
                ei_y_nm2=modulus*props.i_y_m4,ei_z_nm2=modulus*props.i_x_m4)


def response(arm, beam, elbow, q, v, a, torque):
    load = structure.wrench(arm,q,v,a,0.,[0.,0.,0.])
    residual = abs(load["projected_elbow_output_nm"] - torque[elbow])
    if not math.isfinite(residual) or residual > 1e-8:
        raise ValueError("Reconstructed root moment disagrees with applied elbow torque")
    data = structure.beam.response(arm,beam,(q,v,a),0.,load,"effective")
    return data, float(residual)


def replay(arm, trial, dt, run, props):
    hz = run["plant_hz"]
    knots = [np.asarray(row["retained_q_rad"]) for row in trial["rows"]]
    deadlines = {s["time_s"]:s for s in run["sites"]}
    finish = max(deadlines)
    commands = {r["time_s"]:r for r in run["commands"]}
    clock = sorted(set(deadlines) | set(commands) | {i/hz for i in range(math.ceil(finish*hz))})
    planned = base.command_times(finish)
    command_ends = dict(zip(planned,planned[1:]+[finish]))
    q, v = knots[0].copy(), np.zeros_like(knots[0])
    beam = props["length_m"],props["ei_y_nm2"],props["ei_z_nm2"]
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    series, peaks = [], {}
    max_projection = max_position_error = 0.
    torque = None

    def sample(t, side, a):
        nonlocal max_projection
        data, residual = response(arm,beam,elbow,q,v,a,torque)
        max_projection = max(max_projection,residual)
        series.append([t,side,data["peak_stress_pa"],data["tip_displacement_m"]])
        for key in ("peak_stress_pa","tip_displacement_m"):
            if key not in peaks or data[key] > peaks[key][key]:
                peaks[key] = dict(time_s=t,side=side,q_rad=q.tolist(),qd_rad_s=v.tolist(),
                                  qdd_rad_s2=a.tolist(),applied_nm=torque.tolist(),**data)

    for i,t in enumerate(clock):
        if run["failure"] and t >= run["failure"]["time_s"]:
            break
        if t in deadlines:
            site = deadlines[t]
            xyz = forward_kinematics(arm,q).tool_position()
            miss = abs(math.dist(xyz,trial["rows"][site["site"]]["goal_m"]) - site["error_m"])
            if miss > 1e-12:
                raise ValueError("Reconstructed deadline differs from source")
            max_position_error = max(max_position_error,miss)
        if torque is not None and (t in commands or t == finish):
            sample(t,"left",base.fb.forward_dynamics(arm,q,v,torque,2700.))
        if t == finish:
            break
        if t in commands:
            seg = min(int(t/dt),len(knots)-2)
            qr,vr,_ = base.retime.policy.segments.quintic(knots[seg],knots[seg+1],(t-seg*dt)/dt,dt)
            ar = slowing.shelf.position.position_acceleration(knots,dt,t,command_ends[t],vr)
            requested = base.fb.requested_torque(arm,q,v,ar+base.fb.KP*(qr-q)+base.fb.KD*(vr-v))
            torque = np.array(commands[t]["applied_nm"])
            if (not np.allclose(requested,commands[t]["requested_nm"],rtol=0,atol=1e-12)
                or not np.array_equal(np.clip(requested,-10.,10.),torque)):
                raise ValueError("Reconstructed command differs from archived torque")
        accelerations = []
        def solve(*args):
            a = base.fb.forward_dynamics(*args)
            accelerations.append(a)
            return a
        q_next,v_next = base.fb.midpoint_step(arm,q,v,torque,clock[i+1]-t,plant_acceleration=solve)
        sample(t,"right" if t in commands else "interior",accelerations[0])
        invalid = not np.isfinite([q_next,v_next]).all() or not arm.within_limits(q_next,tol=0.)
        expected_stop = run["failure"] is not None and clock[i+1] == run["failure"]["time_s"]
        if invalid != expected_stop:
            raise ValueError("Reconstructed termination differs from source")
        q,v = q_next,v_next
    return dict(plant_hz=hz,source_run_sha256=base.retime.policy.learned.bc._digest(run),
                sites=run["sites"],passes_all=run["passes_all"],failure=run["failure"],
                max_elbow_residual_nm=max_projection,max_deadline_discrepancy_m=max_position_error,
                samples=series,peaks=peaks)


def evaluate(case, route):
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    trial = route["policies"][case["policy"]]
    if (bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"] or
        bc._digest(trial)!=case["reference_sha256"] or case["task_id"]!=slowing.shelf.SHELF_ID):
        raise ValueError("Unmatched geometry or reference")
    props = section(arm)
    trials = []
    for src in case["trials"]:
        runs = None if src["runs"] is None else [replay(arm,trial,src["segment_s"],r,props) for r in src["runs"]]
        trials.append(dict(multiplier=src["multiplier"],segment_s=src["segment_s"],runs=runs))
    return {**{k:v for k,v in case.items() if k!="trials"},"beam":props,"trials":trials}


def study():
    load = base.retime.policy.segments.load
    src = load(*SOURCE)
    frozen = load(*base.retime.SOURCE)
    if (src["sources"][base.retime.SOURCE[0]] != base.retime.SOURCE[1] or
        (frozen["protocol"]["density_kg_m3"],frozen["protocol"]["payload_kg"])!=(2700.,0.)):
        raise ValueError("Changed reference or load assumptions")
    cases = src["cases"]
    routes = {r["record_id"]:r for r in frozen["records"]}
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(evaluate,cases,[routes[c["record_id"]] for c in cases]))
    return dict(schema="daedalus.cartesian_shelf_structure.v1", sources={**src["sources"],SOURCE[0]:SOURCE[1]},
                split=src["split"],task_id=src["task_id"],payload_kg=0.,density_kg_m3=2700.,
                samples_columns=["time_s","side","max_abs_root_corner_normal_stress_pa","forearm_tip_transverse_displacement_m"],
                cases=results,scope="Exploratory reuse. Unloaded rigid arm; self and downstream gravity, translational and rotary inertia. "
                      "Independent instantaneous clamped-beam equilibria at integration boundaries, both sides of command switches. "
                      "No vibration, deformation feedback, between-sample bound, material strength or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,allow_nan=False,separators=(",",":")))
