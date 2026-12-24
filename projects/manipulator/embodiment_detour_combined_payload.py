"""Known 125 g TCP point mass on the archived nominal combined detour."""
from functools import partial
from itertools import combinations
import json
import math
import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_cartesian_arch_payload as payload
from . import embodiment_detour_nominal_combined as combined

parent = combined.source.earlier.parent
replay = parent.replay
digest = replay.ticks.parent.digest
SOURCE = combined.SLOW_PATH.with_name("embodiment-detour-nominal-combined-v1.json")
SHA = "ad57d6e15c68c74031e80e74926454294d41a35e9ec5859175d01f2fe05dd770"
MASS = .125
solve = partial(payload.point.acceleration, delta=0., payload_kg=MASS)


def assembly():
    stock = replay.ticks.parent.stock
    arm = stock._changed_forearm_length(stock.build_arm(), 0.)
    arm.link("base_column").genome.section.outer_height_m = .15
    arm.link("forearm").genome.section.wall_thickness_m = .0045
    return arm


def reference(knots, periods, tick):
    if len(knots) == 1:
        return np.array(knots[0]), np.zeros(6), np.zeros(6)
    for i, count in enumerate(periods):
        if tick < count or i == len(periods)-1:
            return replay.SCHEDULE.parent.beam.tracking.prior.state(
                np.array(knots[i]), np.array(knots[i+1]), tick/count, count/32)
        tick -= count


def phase(arm, q, v, knots, periods, goal, control, protocol):
    beam = replay.SCHEDULE.parent.beam.beam
    props = beam.section(arm)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm")
    trace, samples = [], []
    previous = stop = None
    clips = 0
    for tick in range(sum(periods)+1):
        ref, speed, acc = reference(knots, periods, tick)
        if ref.tolist() != control[tick]["reference_q_rad"] or tick/32 != control[tick]["time_s"]:
            raise ValueError("Reference differs from zero-payload control")
        error = math.dist(forward_kinematics(arm,q).tool_position(), goal)
        row = dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),
                   reference_q_rad=ref.tolist(),task_error_m=error,command=None)
        trace.append(row)
        applied = None
        if tick < sum(periods):
            requested = payload.torque(arm,q,v,acc+36*(ref-q)+12*(speed-v),MASS)
            if not np.isfinite(requested).all():
                raise ValueError("Nonfinite requested torque")
            applied = np.clip(requested,-4.,4.)
            joints = np.flatnonzero(requested!=applied).tolist()
            clips += bool(joints)
            row["command"] = dict(requested_nm=requested.tolist(),applied_nm=applied.tolist(),clipped_joints=joints)
        for side, tau in (("left",previous),("right",applied)):
            if tau is None:
                continue
            a = solve(arm,q,v,tau,2700.)
            result = beam.response(arm,props,(q,v,a),MASS,tau,elbow)
            samples.append(dict(tick=tick,side=side,stress_pa=result["peak_stress_pa"],
                                displacement_m=result["tip_displacement_m"],
                                projection_error_nm=result["elbow_projection_error_nm"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=sub+1,reason="nonfinite_or_travel")
                break
        if stop:
            break
        previous = applied
    run = dict(trace=trace,stop=stop,completed=stop is None,goal_pass=error<=protocol["goal_limit_m"] if not stop else None,
               terminal_task_error_m=error if not stop else None,clipped_commands=clips)
    peaks = {k:max(samples,key=lambda s:s[k]) for k in ("stress_pa","displacement_m")}
    checks = {k:peaks[k][k]<=protocol[limit] if not stop else None for k,limit in (
        ("stress_pa","stress_limit_pa"),("displacement_m","displacement_limit_m"))}
    return run, dict(samples=samples,peaks=peaks,checks=dict(tracking=run["goal_pass"],**checks))


def audit():
    pinned = replay.DYNAMICS.paired.bundle.pinned
    zero = pinned(SOURCE,SHA)
    refs = pinned(combined.source.SOURCE_PATH,combined.source.SOURCE_SHA)
    first,second = refs["first_reference"],refs["second_reference"]
    arm = assembly()
    if (digest(arm.model_dump(mode="json")) != zero["design_sha256"] or
        digest([first,second]) != zero["reference_sha256"] or refs["policy_sha256"] != zero["policy_sha256"]):
        raise ValueError("Assembly, reference or policy mismatch")
    cad = replay.ticks.parent.stock.geometry.cad
    kernel = cad.require_kernel()
    blanks = {}
    for link in arm.links:
        s = link.genome.section
        blanks[link.name] = cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,
                                            kernel,link_frame=True)
    adjacent = {frozenset((j.parent,j.child)) for j in arm.joints}
    start = zero["stages"][0]["run"]["trace"][0]
    q,v = map(np.array,(start["q_rad"],start["qd_rad_s"]))
    stages = []
    release = None
    for idx,(name,knots,goal) in enumerate(zip(("first","hold","second"),(first,[first[-1]],second),
                                             (refs["goals_m"][0],*refs["goals_m"]))):
        baseline = zero["stages"][idx]
        run, beam = phase(arm,q,v,knots,zero["periods"][idx],goal,baseline["run"]["trace"],zero["protocol"])
        stock = []
        for row in run["trace"]:
            frames = forward_kinematics(arm,row["q_rad"]).link_transforms
            bodies = {n:cad._place(b,frames[n],kernel) for n,b in blanks.items()}
            pairs = [dict(pair=[a,b],**cad.measure(bodies[a],bodies[b])) for a,b in combinations(bodies,2)
                     if frozenset((a,b)) not in adjacent]
            stock.append(dict(hold_tick=row["tick"],pairs=pairs))
        stages.append(dict(stage=name,run=run,beam=beam,stock=stock,metrics=parent.metrics(run,beam)))
        if not run["completed"]:
            break
        last = run["trace"][-1]
        q,v = map(np.array,(last["q_rad"],last["qd_rad_s"]))
        if name=="hold":
            release = parent.release.release_checks(dict(run=run,beam=beam,protocol=zero["protocol"],hold_ticks=8,stock=stock))
            if not all(release.values()):
                break
    eligible = (len(stages)==3 and stages[-1]["run"]["goal_pass"] is True and
                all(s["run"]["completed"] and not s["run"]["clipped_commands"]
                    and all(s["beam"]["checks"][k] for k in ("displacement_m","stress_pa"))
                    and all(p["status"]=="positive_gap" for r in s["stock"] for p in r["pairs"]) for s in stages))
    return dict(schema="daedalus.detour_combined_payload.v1",source_sha256=SHA,reference_source_sha256=combined.source.SOURCE_SHA,
                **{k:zero[k] for k in ("design_sha256","reference_sha256","policy_sha256","protocol","goals_m","periods","deadlines_s")},
                payload_kg=MASS,tcp_offset_m=[0.,0.,0.],zero_eligible=zero["route_eligible"],
                zero_phase_metrics=[s["metrics"] for s in zero["stages"]],stages=stages,release_checks=release,
                second_leg_status="executed" if len(stages)==3 else "blocked",route_eligible=eligible)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
