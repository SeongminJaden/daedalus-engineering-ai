"""Timed direct-IK approach between archived Cartesian sites, with actual endpoint stock checks."""
import json
import math
from functools import partial
from itertools import combinations

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_interior_point_wrench as lineage
from . import embodiment_cartesian_arch_payload as dyn
from . import embodiment_independent_stock_contact as cad


def contacts(arm, q, kernel):
    frames = forward_kinematics(arm,q).link_transforms
    solids = {}
    for link in arm.links:
        s = link.genome.section
        body = cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,
                               kernel,link_frame=True)
        solids[link.name] = cad._place(body,frames[link.name],kernel)
    neighbors = {(j.parent,j.child) for j in arm.joints}
    return [dict(pair=[a,b],adjacent=(a,b) in neighbors or (b,a) in neighbors,**cad.measure(solids[a],solids[b]))
            for a,b in combinations(solids,2)]


def measurements(arm, trial, dt, run):
    q = np.array(trial["rows"][0]["retained_q_rad"])
    v = np.zeros_like(q)
    commands = {c["time_s"]:np.array(c["applied_nm"]) for c in run["commands"]}
    finish = run["failure"]["time_s"] if run["failure"] else dt
    clock = sorted({finish,*commands,*(i/800 for i in range(math.ceil(finish*800)))})
    start, target = [np.array(r["goal_m"]) for r in trial["rows"]]
    solve = partial(dyn.point.acceleration,delta=0.,payload_kg=0.)
    samples = []
    for i,t in enumerate(clock):
        u = t/dt
        expected = start + (target-start)*(10*u**3-15*u**4+6*u**5)
        actual = forward_kinematics(arm,q).tool_position()
        samples.append(dict(time_s=t,q_rad=q.tolist(),tcp_m=actual.tolist(),reference_xyz_m=expected.tolist(),
                            error_m=math.dist(actual,expected)))
        if i+1<len(clock):
            if t in commands:
                applied = commands[t]
            q,v = dyn.point.fb.midpoint_step(arm,q,v,applied,clock[i+1]-t,plant_acceleration=solve)
    if not run["failure"] and not math.isclose(samples[-1]["error_m"],run["sites"][-1]["error_m"],abs_tol=1e-12):
        raise ValueError("Reconstructed terminal state differs")
    return samples


def study():
    fixed = lineage.ik.route.local.base.fixed
    src = fixed.load(*lineage.SOURCE)
    route = fixed.load(*lineage.ik.route.SOURCE)
    kernel = cad.require_kernel()
    inputs = []
    for delta in (0.,-.02):
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),delta)
        arm.tool_offset_m += route["extension_local_x_m"]
        rows = []
        for label in ("registered_site","independent_probe"):
            r, = (r for r in src["rows"] if r["forearm_change_m"]==delta and r["case"]==label)
            q = r["ik"]["retarget_q_rad"]
            if (fixed.bc._digest(arm.model_dump(mode="json")) != r["design_sha256"]
                    or forward_kinematics(arm,q).tool_position().tolist() != r["achieved_m"]):
                raise ValueError("Archived direct IK design or state differs")
            rows.append(dict(retained_q_rad=q,goal_m=r["target_m"],passes=r["ik"]["success"]))
        trial = dict(rows=rows)
        inputs.append((arm,trial,dyn.retime(arm,trial,0.)))
    dt = 2*max(t["minimum_common_segment_s"] for _,_,t in inputs) if all(
        t["status"]=="bounded" for _,_,t in inputs) else None
    if dt and any(t["maximum_common_segment_s"] is not None and dt>t["maximum_common_segment_s"] for _,_,t in inputs):
        dt = None
    cases = []
    for arm,trial,timing in inputs:
        case = dict(design_sha256=fixed.bc._digest(arm.model_dump(mode="json")),trial=trial,timing=timing,
                    feedback=None,samples=None,endpoint_contacts=None)
        if dt:
            run = dyn.simulate(arm,trial,dt,0.)
            samples = measurements(arm,trial,dt,run)
            ends = {"start":contacts(arm,samples[0]["q_rad"],kernel),
                    "finish":None if run["failure"] else contacts(arm,samples[-1]["q_rad"],kernel)}
            case.update(feedback={k:run[k] for k in ("sites","commands","failure","clipped_commands","passes_all")},
                        samples=samples,endpoint_contacts=ends)
        cases.append(case)
    return dict(schema="daedalus.arch_interior_point_approach.v1",sources=dict([lineage.SOURCE,lineage.ik.route.SOURCE]),
                task=src["parent_task"],seed_sha256=src["seed_sha256"],policy_contract_sha256=src["parent_policy_contract_sha256"],
                duration_s=dt,control_hz=40,plant_hz=800,kp=36,kd=12,torque_cap_nm=10,payload_kg=0,
                protocol="Both arms start at their archived registered-site IK state, assumed at rest. "
                "The same joint-space quintic time law is applied to each arm's direct-IK knots. Duration is "
                "twice the slower 21-sample torque-bound minimum. Cartesian error references a straight "
                "line with the same time law. Frozen policy supplied original seed only. Stock checks at "
                "two simulated endpoint states include adjacent pairs as material diagnostics. No housing, "
                "external tool wrench, swept clearance, contact dynamics or hardware assessment.",cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
