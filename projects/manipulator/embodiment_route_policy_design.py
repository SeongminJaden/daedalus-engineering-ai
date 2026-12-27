"""Select a design and uninterrupted policy for the registered two-mark route."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_learned_drain_replay as comparison
from . import embodiment_frame_cam_follower_choice as designs

route, learned, io = comparison.route, comparison.learned, comparison.io
DIAGNOSTIC = ("embodiment-learned-drain-replay-v1.json",
              "b0881b2f65a41087895f42d3fa9d8ed06870a52e762eabc59916d91ca0f84fff")


def observed(doc, start):
    run = doc["run"]
    comparison.verify_trace(run, start)
    if not all(doc["checks"].values()) or doc["status"] != "passed" or run["trace"][-1]["tick"] != 64:
        raise ValueError("Incomplete registered execution")
    end = {k:run["trace"][-1][k] for k in start}
    if end != doc["qualified_end"]:
        raise ValueError("Terminal state mismatch")
    return dict(status="passed", start_kind="achieved", start_sha256=io.digest(start),
                end_sha256=io.digest(end), trace_sha256=run["trace_sha256"], checks=doc["checks"],
                static_position_error_m=doc["target_static"]["error_m"], tracking_m=run["trace"][-1]["error_m"],
                torque_nm=run["peak_requested_nm"], stress_pa=run["stress_pa"])


def choose(rows, release_hash):
    eligible = []
    for row in rows:
        a,b = row["marks"]
        if (row["mass_pass"] and all(m["status"]=="passed" and m.get("trace_sha256")
                and m.get("start_kind")=="achieved" and m.get("checks") and all(m["checks"].values()) for m in (a,b))
                and a["start_sha256"]==release_hash and a.get("end_sha256") and b["start_sha256"]==a["end_sha256"]):
            eligible.append((row["mass_kg"],row["design"],row["policy"]))
    return list(min(eligible)[1:]) if eligible else None


def report():
    src = route.seq.prior.replay.source
    refs = (route.drain.RELEASE,comparison.CONTROL,DIAGNOSTIC,comparison.MODEL,designs.LENGTHS,src.NOMINAL)
    label,drain,diag,reg,lengths,donor = map(io.pinned,refs)
    p = label["plan"]
    start = label["release"]
    handoff = route.achieved(label)
    identity = p["design"]
    caps = p["caps"]
    if (io.digest(start)!=p["release_sha256"] or io.digest(p)!=label["plan_sha256"]
            or drain["registration"]["design"]!=identity or drain["start"]!=handoff or diag["achieved_state"]!=handoff
            or diag["registration_sha256"]!=io.digest(drain["registration"])
            or diag["model_sha256"]!=reg["model"]["sha256"] or reg["frozen_baseline_sha256"]!=p["model"]
            or drain["registration"]["caps"]!=caps or donor["identity"]!=identity):
        raise ValueError("Mismatched protocol or plant")
    first,second = observed(label,start),observed(drain,handoff)
    if diag["radial"]["trace_sha256"] != second["trace_sha256"]:
        raise ValueError("Unmatched radial diagnostic")
    dowel = route.seq.prior.static.dowel
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props = geo.properties(arm)
    tool = forward_kinematics(arm,start["q_rad"]).tool_position()
    if props!=donor["properties"] or tool.tolist()!=label["tool_m"]:
        raise ValueError("Invalid initial tool or geometry")
    goal = p["goal_m"]
    lessons,_,base = learned.training(learned.fmt.ROOT)
    if reg["model"]["body"]["train_sha256"]!=io.digest(lessons) or not label["admission"]["admitted"]:
        raise ValueError("Unexpected training or request")
    pred = learned.score(reg["model"],base,lessons,dict(tool_m=tool.tolist(),goal_m=goal,label_m=np.subtract(goal,tool).tolist()))
    delta = pred["command_delta_m"]["regression"]
    entry = dict(status="abstained",start_kind="achieved",start_sha256=io.digest(start),trace_sha256=None,
                 command_m=None,command_error_m=pred["errors_m"]["regression"],static=None,checks=None)
    if delta is not None:
        cmd = (tool+delta).tolist()
        ik = bc.solve_position(arm,cmd,start["q_rad"],.0001,[4.]*6,70,2700.)
        entry.update(command_m=cmd,ik=ik,status="ik_failed")
        if ik["position_status"]=="reached" and ik["within_joint_limits"]:
            stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
            ep = dowel.endpoint(arm,props,stock,ik["retarget_q_rad"],goal,identity["mass_kg"],dict(donor,payload_kg=.150))
            entry.update(static=ep,status="dynamics_unobserved" if ep["eligible"] else "static_failed")
    rows = []
    for d in lengths["cases"]:
        short = d["length_case"]=="short"
        if short and d["design_sha256"]!=identity["arm_sha256"]:
            raise ValueError("Mismatched short design")
        for policy in ("radial","regression"):
            mass = d["modeled_mass_kg"]
            blocked = dict(status="blocked_predecessor",start_kind=None,trace_sha256=None)
            marks = ([first,second] if policy=="radial" else [entry,blocked]) if short else [
                dict(status="mass_failed" if mass>caps["mass_kg"] else "commissioning_unobserved",
                     start_kind=None,trace_sha256=None),blocked]
            rows.append(dict(design=d["length_case"],design_sha256=d["design_sha256"],mass_kg=mass,
                             mass_pass=mass<=caps["mass_kg"],policy=policy,marks=marks))
    return dict(schema="daedalus.route_policy_design.v1",sources=dict(refs),caps=caps,
                protocol=dict(payload_kg=p["payload_kg"],ticks_per_mark=[64,64],goal_tolerance_m=p["limits"]["goal_limit_m"],
                              ik_tolerance_m=dowel.TASK["ik_tolerance_m"],goals_m=[goal,drain["registration"]["goal_m"]],
                              policy_hashes=dict(regression=reg["model"]["sha256"],radial=p["model"])),
                rows=rows,selected=choose(rows,p["release_sha256"]),
                separate_regression_drain_diagnostic=dict(start_kind="achieved_with_radial_predecessor",
                    start_sha256=io.digest(handoff),status=diag["status"],static_goal_error_m=diag["target_static"]["error_m"],
                    trace_sha256=None),scope="Reused synthetic route; minimum mass among fully observed continuous passes. "
                    "Nominal has no commissioned route release. A short-arm joint vector prescribed on nominal cannot qualify.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
