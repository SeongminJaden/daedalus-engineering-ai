"""Replay one saved gated XYZ command through the authored shelf wrist-fold planner."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_shelf_clone_rotations as source

SHA = "922110b0646fd86e71a4259185e22c15bed18e3c39129772b860add17c34cf70"
ARCHIVE = source.ARCHIVE.with_name("embodiment-shelf-clone-first-leg-v1.json")
handoff = source.prior.entry.handoff
first = handoff.first


def execute(arm, control, decision):
    if decision["status"] == "abstained_outside_hull" and decision["command_target_xyz_m"] is None:
        return dict(status="abstained", ik=None, run=None, passes=None)
    if decision["status"] != "issued" or decision["command_target_xyz_m"] is None:
        raise ValueError("Inconsistent policy command")
    goal, command = control["goal_m"], decision["command_target_xyz_m"]
    sites = first.timing.prior.via.direct.postures.sites
    loaded = sites.short.loaded
    ik = sites.ik.solve_position(arm,command,control["ik_seed_q_rad"],.0001,[4.]*6,70,2700.)
    if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
        return dict(status="blocked_by_ik",ik=ik, run=None, passes=False)
    start = np.array(control["start_q_rad"])
    end = np.array(ik["retarget_q_rad"])
    via = start + (3/8)*(end-start)
    via[4] -= 1.
    knots = [start.tolist(),via.tolist(),end.tolist()]
    if not arm.within_limits(via,tol=0.):
        return dict(status="blocked_by_via_limit",ik=ik,knots=knots,run=None,passes=False)
    periods = control["periods"]
    ref = [dict(time_s=t/32,reference_q_rad=loaded.reference(knots,periods,t)[0].tolist()) for t in range(97)]
    run, beam = loaded.phase(arm,start,np.array(control["start_qd_rad_s"]),knots,periods,goal,ref,control["limits"])
    trace = run["trace"]
    final_xyz = forward_kinematics(arm,trace[-1]["q_rad"]).tool_position().tolist()
    measure = sites.short.schedule.stock_evaluator(arm)
    stock = [measure(s) for s in trace]
    failures = [dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    clear = all(len(s["pairs"])==10 for s in stock) and not failures
    closest = min(((p["distance_mm"],s["hold_tick"],p["pair"]) for s in stock for p in s["pairs"]))
    checks = dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                  sampled_stock_clear=clear if run["completed"] or not clear else None)
    return dict(status="completed" if run["completed"] else "stopped",ik=ik,knots=knots,
                reference_sha256=loaded.digest(ref),trace_sha256=loaded.digest(trace),
                metrics=sites.short.parent.metrics(run,beam),effort=first.timing.effort(run),
                checks=checks,passes=all(v is True for v in checks.values()),start=trace[0],final=trace[-1],
                final_xyz_m=final_xyz,achieved_to_command_m=math.dist(final_xyz,command),
                achieved_to_goal_m=math.dist(final_xyz,goal),beam_sha256=loaded.digest(beam["samples"]),
                stock=dict(count=sum(len(s["pairs"]) for s in stock),minimum_mm=closest[0],tick=closest[1],
                           pair=closest[2],failures=failures,digest=loaded.digest(stock)))


def audit():
    pin = source.prior.bundle.pinned
    policy = pin(source.ARCHIVE,SHA)
    control = pin(handoff.SOURCE,handoff.SHA)
    arm,*_ = first.timing.prior.via.direct.postures.sites.short.sources()
    req = policy["request"]
    decision = source.prior.issue(policy["model"],req["tool_xyz"],req["goal_xyz"])
    if (source.digest(policy["model"])!=policy["model_sha256"] or decision!=policy["rotated"]
        or control["goal_m"]!=req["goal_xyz"] or control["start_q_rad"]!=policy["seed_q_rad"]
        or control["design_sha256"]!=policy["design_sha256"] or source.digest(arm.model_dump(mode="json"))!=policy["design_sha256"]
        or control["source_task_id"]!=policy["task_id"] or control["split"]!=policy["split"]
        or control["periods"]!=[36,60] or control["payload_kg"]!=.125
        or forward_kinematics(arm,control["start_q_rad"]).tool_position().tolist()!=req["tool_xyz"]):
        raise ValueError("Shelf policy, timing or arm identity mismatch")
    fold, = [r for r in control["runs"] if r["name"]=="fold"]
    return dict(schema="daedalus.shelf_clone_first_leg.v1",sources={source.ARCHIVE.name:SHA,handoff.SOURCE.name:handoff.SHA},
                **{k:control[k] for k in ("task","split","source_task_id","source_record_id","site_index","goal_m",
                                          "design_sha256","payload_kg","periods","deadline_s","limits","controller_hz","plant_hz","kp","kd")},
                request=req,policy_sha256=policy["model_sha256"],decision=decision,
                command_to_goal_m=policy["command_to_goal_m"], baseline_decision=policy["baseline"],
                unrotated_decision=policy["unrotated"],further_sites_queried=0,
                control=dict(**{k:fold[k] for k in ("reference_sha256","metrics","checks","passes","effort")},
                             min_stock_gap_mm=min(s["min_gap_mm"] for s in fold["stock"])),
                trial=execute(arm,control,decision))


if __name__ == "__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
