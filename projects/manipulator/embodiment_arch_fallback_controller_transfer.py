"""Cross the two frozen forearm controller models and plants on the timed fallback."""
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_fallback_wall_feedback as baseline

SOURCE = ("embodiment-arch-fallback-wall-feedback-v1.json",
          "c089890f6509bbb577911b33173de58f6dbde5bad8c51ce98a6f89c0e3a284a7")


def replay(plant, controller, trial, dt):
    dyn = baseline.dyn
    start, target = trial["rows"]
    knots = [np.asarray(row["retained_q_rad"]) for row in (start, target)]
    q, v = knots[0].copy(), np.zeros_like(knots[0])
    ticks = dyn.base.command_times(dt)
    hold_end = dict(zip(ticks, ticks[1:] + [dt]))
    clock = sorted({*ticks, dt, *(i/800 for i in range(math.ceil(dt*800)))})
    solve = partial(dyn.point.acceleration, delta=0., payload_kg=0.)
    commands = []
    failure = None
    for t, end in zip(clock, clock[1:]):
        if t in hold_end:
            qr, vr, _ = dyn.base.retime.policy.segments.quintic(*knots, t/dt, dt)
            ar = dyn.structure.slowing.shelf.position.position_acceleration(knots,dt,t,hold_end[t],vr)
            requested = dyn.torque(controller, q, v, ar + 36*(qr-q) + 12*(vr-v), 0.)
            applied = np.clip(requested, -10., 10.)
            commands.append(dict(time_s=t, requested_nm=requested.tolist(), applied_nm=applied.tolist(),
                                 clipped=bool(np.any(applied != requested))))
        q, v = dyn.point.fb.midpoint_step(plant,q,v,applied,end-t,plant_acceleration=solve)
        if not np.isfinite([q,v]).all() or not plant.within_limits(q,tol=0.):
            failure = dict(time_s=end,status="nonfinite_or_travel_failure")
            break
    def site(i, joints, row):
        error = math.dist(forward_kinematics(plant,joints).tool_position(),row["goal_m"])
        return dict(site=i,time_s=i*dt,error_m=error,passes=error <= .001)
    sites = [site(0,knots[0],start), site(1,q,target) if failure is None else
             dict(site=1,time_s=dt,error_m=None,passes=None)]
    run = dict(sites=sites, failure=failure, passes_all=all(s["passes"] is True for s in sites),
               commands=commands, clipped_commands=sum(c["clipped"] for c in commands))
    for key in ("requested_nm", "applied_nm"):
        run["peak_absolute_"+key] = np.max(np.abs([c[key] for c in commands]),axis=0).tolist()
    return run


def study():
    grid = baseline.segment.support.grid
    fixed = grid.fixed
    source = fixed.load(*SOURCE)
    geom = fixed.load(*baseline.WALL)
    route_file = grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    arm = fixed.bc.build_arm()
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = geom["base_outer_height_mm"]/1000
    trial = source["reference"]
    if (source["sources"][baseline.WALL[0]] != baseline.WALL[1] or source["sources"][route_file[0]] != route_file[1]
            or fixed.bc._digest(trial) != source["reference_sha256"] or source["policy_command"] is not None):
        raise ValueError("Reference, model sources or abstention changed")
    models = {s: baseline.section_arm(arm,(50,70,s)) for s in (2,4)}
    archived = {c["wall_mm"]: c for c in source["cases"]}
    for s, model in models.items():
        if fixed.bc._digest(model.model_dump(mode="json")) != archived[s]["design_sha256"]:
            raise ValueError("Forearm identity changed")
    cases = []
    for p, plant in models.items():
        for c, controller in models.items():
            run = replay(plant,controller,trial,source["duration_s"])
            control = archived[p]["feedback"]
            if p == c and run != control:
                raise ValueError("Matched closed-loop replay differs from archived control")
            result, ref = run["sites"][-1]["error_m"], control["sites"][-1]["error_m"]
            cases.append(dict(plant_wall_mm=p,controller_wall_mm=c,plant_sha256=archived[p]["design_sha256"],
                              controller_sha256=archived[c]["design_sha256"],feedback=run,
                              terminal_error_delta_vs_matched_m=None if result is None or ref is None else result-ref,
                              peak_applied_delta_vs_matched_nm=np.subtract(run["peak_absolute_applied_nm"],
                                                                           control["peak_absolute_applied_nm"]).tolist()))
    return dict(schema="daedalus.arch_fallback_controller_transfer.v1",sources=dict([SOURCE,baseline.WALL,route_file]),
                **{k:source[k] for k in ("task","pair_id","target_sha256","seed_sha256","policy_contract_sha256",
                                         "checkpoint_file_sha256","mode","policy_command","reference_sha256",
                                         "duration_s","protocol")},cases=cases,
                scope="Only the inverse-dynamics model wall changes within each plant pair. Each update uses the "
                      "simulated plant's current joint state and velocity. No refit, policy query, new timing, "
                      "payload, external wrench, collision or hardware evaluation. One synthetic fallback.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
