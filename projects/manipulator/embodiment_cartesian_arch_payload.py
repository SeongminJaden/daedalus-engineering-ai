"""Fixed arch translations with payload-specific reference-arm retiming and matched feedback."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cartesian_arch_origins as arch
from . import embodiment_behavior_clone_payload_terms as point

family = arch.family
base = family.base
structure = arch.wall.structure
SOURCE = ("embodiment-cartesian-arch-origins-v1.json",
          "00307296be9b45286b4e9e7159922f78319ff809d518abaec59798504fb77f2e")
MASSES = (0., .25, .5)
TCP = (0., 0., 0.)


def torque(arm, q, v, a, mass):
    inertia, gravity, velocity = point.terms(arm, q, v, mass)
    return base.fb.requested_torque(arm, q, v, a) + inertia @ a + gravity + velocity


def retime(arm, trial, mass):
    if not all(r["passes"] for r in trial["rows"]):
        return dict(status="missing_waypoint", minimum_common_segment_s=None)
    knots = [np.array(r["retained_q_rad"]) for r in trial["rows"]]
    lower, upper, witness = 0., math.inf, None
    for i, (a, b) in enumerate(zip(knots, knots[1:])):
        for k in range(21):
            q, v, acc = base.retime.policy.segments.quintic(a, b, k/20, 1.)
            zero = np.zeros_like(v)
            gravity = torque(arm, q, zero, zero, mass)
            dynamic = torque(arm, q, v, acc, mass) - gravity
            for j, (g, d) in enumerate(zip(gravity, dynamic)):
                bounds = base.retime.interval(g, d, 10.)
                if bounds is None:
                    return dict(status="infeasible_sample", minimum_common_segment_s=None, witness=[i,k,j])
                lower = max(lower, bounds[0])
                if bounds[1] < upper:
                    upper, witness = bounds[1], (i,k,j)
    if witness is None or upper <= 0 or upper < lower:
        return dict(status="no_bounded_duration", minimum_common_segment_s=None)
    dt = 1/math.sqrt(upper)
    i, k, j = witness
    def direct(seconds):
        q, v, a = base.retime.policy.segments.quintic(knots[i], knots[i+1], k/20, seconds)
        return float(torque(arm, q, v, a, mass)[j])
    at, shorter = direct(dt), direct(.99*dt)
    if abs(abs(at)-10.) > 1e-8 or abs(shorter) <= 10:
        raise ValueError("Direct loaded boundary verification failed")
    return dict(status="bounded" if lower <= upper/4 else "doubled_duration_outside_interval",
                minimum_common_segment_s=dt, maximum_common_segment_s=1/math.sqrt(lower) if lower else None,
                witness=[i,k,j], boundary_nm=at, one_percent_shorter_nm=shorter)


def simulate(arm, trial, dt, mass):
    knots = [np.array(r["retained_q_rad"]) for r in trial["rows"]]
    q, v = knots[0].copy(), np.zeros_like(knots[0])
    deadlines = {i*dt:i for i in range(len(knots))}
    finish = max(deadlines)
    updates = base.command_times(finish)
    commands = dict(zip(updates, updates[1:]+[finish]))
    clock = sorted(set(deadlines) | set(commands) | {i/800 for i in range(math.ceil(finish*800))})
    solve = partial(point.acceleration, delta=0., payload_kg=mass)
    props = structure.section(arm)
    beam = props["length_m"], props["ei_y_nm2"], props["ei_z_nm2"]
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    peaks, log, sites = {}, [], []
    applied = failure = None
    max_residual, samples = 0., 0
    def sample(t, side, a):
        nonlocal max_residual, samples
        load = structure.structure.wrench(arm,q,v,a,mass,TCP)
        residual = abs(load["projected_elbow_output_nm"]-applied[elbow])
        if not np.isfinite(residual) or residual > 1e-8:
            raise ValueError("Loaded wrench disagrees with applied elbow torque")
        max_residual = max(max_residual, residual)
        samples += 1
        data = structure.structure.beam.response(arm,beam,(q,v,a),mass,load,"effective")
        for key in ("peak_stress_pa","tip_displacement_m"):
            if key not in peaks or data[key] > peaks[key][key]:
                peaks[key] = dict(time_s=t,side=side,**data)
    for t, end in zip(clock,clock[1:]+[None]):
        if t in deadlines:
            i = deadlines[t]
            err = math.dist(forward_kinematics(arm,q).tool_position(),trial["rows"][i]["goal_m"])
            sites.append(dict(site=i,time_s=t,error_m=err,passes=err<=.001))
        if applied is not None and (t in commands or end is None):
            sample(t,"left",solve(arm,q,v,applied,2700.))
        if end is None:
            break
        if t in commands:
            i = min(int(t/dt),len(knots)-2)
            qr,vr,_ = base.retime.policy.segments.quintic(knots[i],knots[i+1],(t-i*dt)/dt,dt)
            ar = structure.slowing.shelf.position.position_acceleration(knots,dt,t,commands[t],vr)
            requested = torque(arm,q,v,ar+36*(qr-q)+12*(vr-v),mass)
            applied = np.clip(requested,-10.,10.)
            log.append(dict(time_s=t,requested_nm=requested.tolist(),applied_nm=applied.tolist(),
                            clipped=bool(np.any(requested!=applied))))
        a = solve(arm,q,v,applied,2700.)
        sample(t,"right" if t in commands else "interior",a)
        h = end-t
        vmid = v+.5*h*a
        amid = solve(arm,q+.5*h*v,vmid,applied,2700.)
        q,v = q+h*vmid,v+h*amid
        if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
            failure = dict(time_s=end,status="nonfinite_or_travel_failure")
            break
    sites.extend(dict(site=i,time_s=i*dt,error_m=None,passes=None) for i in range(len(sites),len(knots)))
    return dict(sites=sites,commands=log,failure=failure,passes_all=all(s["passes"] is True for s in sites),
                clipped_commands=sum(c["clipped"] for c in log),peaks=peaks,structural_samples=samples,
                max_elbow_residual_nm=max_residual)


def evaluate(job):
    route, name, mass, controls = job
    ref = family.bc._changed_forearm_length(family.bc.build_arm(),.02)
    trial = route["policies"][name]
    if family.digest(ref.model_dump(mode="json")) != route["design_sha256"]:
        raise ValueError("Reference arm mismatch")
    bound = retime(ref,trial,mass)
    dt = 2*bound["minimum_common_segment_s"] if bound["status"]=="bounded" else None
    runs = []
    for dims in family.single.SHAPES:
        shape = "x".join(map(str,dims))
        old, = (r for r in controls if r["shape"]==shape)
        arm = arch.wall.section_arm(ref,dims)
        if (family.digest(arm.model_dump(mode="json")) != old["design_sha256"]
                or family.digest(trial)!=old["reference_sha256"] or old["task_id"]!=route["task_id"]):
            raise ValueError("Unpaired design or reference")
        if mass == 0:
            if dt is None or not math.isclose(dt,old["segment_s"],rel_tol=1e-12):
                raise ValueError("Unloaded retiming differs from frozen reference")
            run = dict(**old["run"],peaks=old["structural"]["peaks"],structural_samples=old["structural"]["sample_count"],
                       max_elbow_residual_nm=old["structural"]["max_elbow_residual_nm"])
        else:
            run = simulate(arm,trial,dt,mass) if dt else None
        runs.append(dict(shape=shape,design_sha256=old["design_sha256"],parent_row_sha256=family.digest(old),run=run))
    return dict(task_id=route["task_id"],record_id=route["record_id"],origin_m=route["target_base_m"][0],
                policy=name,reference_sha256=family.digest(trial),reference_design_sha256=route["design_sha256"],
                payload_kg=mass,retiming=bound,segment_s=dt,candidates=runs)


def study():
    src = base.retime.policy.segments.load(*SOURCE)
    if src["protocol_sha256"]!=arch.PROTOCOL_SHA256 or family.digest(src["protocol"])!=arch.PROTOCOL_SHA256:
        raise ValueError("Changed arch protocol")
    jobs = [(r,n,m,[c for c in src["runs"] if c["record_id"]==r["record_id"] and c["policy"]==n])
            for r in src["references"] for n in family.single.POLICIES for m in MASSES]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(evaluate,jobs))
    return dict(schema="daedalus.cartesian_arch_payload.v1",source_sha256=SOURCE[1],
                teacher_sha256=src["teacher_sha256"],checkpoint_sha256=src["checkpoint_sha256"],
                protocol=dict(payloads_kg=MASSES,tool_local_com_m=TCP,gains=[36,12],control_hz=40,plant_hz=800,
                              torque_limit_nm=10,retiming_reference_mm=[50,70,4],samples_per_segment=21,multiplier=2),
                cases=results,scope="Four frozen arch translations. Matched known payload in plant and controller. "
                "Instantaneous clamped-beam response; discrete samples only, no allowable or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,allow_nan=False,separators=(",",":")))
