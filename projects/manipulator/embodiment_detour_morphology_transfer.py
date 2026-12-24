"""Replay frozen short-arm joint references on one nominal plant under the release protocol."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_detour_release_gap_refinement as archive

release=archive.release
replay=release.hold.residual.previous.parent.prior


def hold_run(arm,last,h):
    """Use the original controller with precisely constant qref and zero derivatives."""
    servo=replay.SCHEDULE.servo
    ref=np.array(h["reference_q_rad"])
    q,v=map(np.array,(last["q_rad"],last["qd_rad_s"]))
    trace,clips,stop=[],0,None
    for i in range(9):
        err=math.dist(forward_kinematics(arm,q).tool_position(),h["goal_m"])
        s=dict(time_s=i/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),task_error_m=err,command=None)
        trace.append(s)
        if i==8:
            break
        torque=servo.requested_torque(arm,q,v,servo.KP*(ref-q)-servo.KD*v)
        if not np.isfinite(torque).all():
            stop=dict(tick=i,reason="nonfinite_command")
            break
        applied=np.clip(torque,-4.,4.)
        clipped=np.flatnonzero(torque!=applied).tolist()
        clips+=bool(clipped)
        s["command"]=dict(requested_nm=torque.tolist(),applied_nm=applied.tolist(),clipped_joints=clipped)
        for sub in range(8):
            q,v=servo.midpoint_step(arm,q,v,applied,1/256)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop=dict(tick=i,substep=sub+1,reason="nonfinite_or_travel")
                break
        if stop:
            break
    return dict(trace=trace,cap_nm=4.,stop=stop,completed=stop is None,clipped_commands=clips,
                goal_pass=err<=.001 if stop is None else None,terminal_task_error_m=err if stop is None else None)


def metrics(run,beam):
    return dict(error_m=run["terminal_task_error_m"],stop=run["stop"],clips=run["clipped_commands"],
                peak_requested_nm=max((abs(v) for s in run["trace"] if s["command"] for v in s["command"]["requested_nm"]),default=None),
                checks=beam["checks"],peaks=beam["peaks"])


def audit():
    pinned=replay.DYNAMICS.paired.bundle.pinned
    short=pinned(archive.SOURCE_PATH,archive.SOURCE_SHA)
    h=pinned(release.HOLD_PATH,release.HOLD_SHA)
    first_src=pinned(release.hold.residual.SOURCE_PATH,release.hold.residual.SOURCE_SHA)
    geom=pinned(replay.DYNAMICS.REPAIR_PATH,replay.DYNAMICS.REPAIR_SHA)
    stock=replay.ticks.parent.stock
    digest=replay.ticks.parent.digest
    arm=stock._changed_forearm_length(stock.build_arm(),0.)
    arm.link("base_column").genome.section.outer_height_m=.15
    nominal_id=next(d for d in geom["designs"] if d["name"]=="nominal")["variants"][1]["design_sha256"]
    donor_id=next(d for d in geom["designs"] if d["name"]=="short")["variants"][1]["design_sha256"]
    if (digest(arm.model_dump(mode="json"))!=nominal_id or short["identities"]["plant"]!=donor_id
        or short["hold_sha256"]!=release.HOLD_SHA or short["source_sha256"]!=release.hold.residual.SOURCE_SHA
        or not short["new_task_pass"]):
        raise ValueError("Design or source mismatch")
    first=first_src["rows"][0]
    initial=first["run"]["trace"][0]
    policy=short["protocol"]
    runs=[replay.execute(arm,np.array(initial["q_rad"]),np.array(initial["qd_rad_s"]),
                         first["reference_knots"],first["periods"],first["goal_m"])]
    if runs[0]["completed"]:
        runs.append(hold_run(arm,runs[0]["trace"][-1],h))
    beams=[replay.SCHEDULE.parent.beam.evaluate(arm,r,policy["stress_limit_pa"],policy["displacement_limit_m"])
           for r in runs]
    kernel=stock.geometry.cad.require_kernel()
    def cad_rows(run):
        return [dict(hold_tick=i,pairs=[p for p in stock.geometry.contacts(arm,s["q_rad"],kernel) if not p["adjacent"]])
                for i,s in enumerate(run["trace"])]
    hold_stock=cad_rows(runs[1]) if len(runs)==2 else []
    checks=(release.release_checks(dict(run=runs[1],beam=beams[1],stock=hold_stock,hold_ticks=8,protocol=policy))
            if len(runs)==2 else {})
    released=bool(checks) and all(checks.values())
    second_stock=None
    if released:
        last=runs[1]["trace"][-1]
        run=replay.execute(arm,np.array(last["q_rad"]),np.array(last["qd_rad_s"]),short["reference_knots"],[20],short["goal_m"])
        runs.append(run)
        beams.append(replay.SCHEDULE.parent.beam.evaluate(arm,run,policy["stress_limit_pa"],policy["displacement_limit_m"]))
        second_stock=cad_rows(run)
    sources=[(first["run"],first["beam"]),(h["run"],h["beam"]),(short["run"],short["beam"])]
    for r,(control,_) in zip(runs,sources):
        if any(a["reference_q_rad"]!=b["reference_q_rad"] or a["time_s"]!=b["time_s"]
               for a,b in zip(r["trace"],control["trace"])):
            raise ValueError("Changed paired reference or clock")
    return dict(schema="daedalus.detour_morphology_transfer.v1",release_sha256=archive.SOURCE_SHA,hold_sha256=release.HOLD_SHA,
                first_sha256=release.hold.residual.SOURCE_SHA,geometry_sha256=replay.DYNAMICS.REPAIR_SHA,
                donor_policy_sha256=short["identities"]["policy"],design_sha256=dict(short=donor_id,nominal=nominal_id),
                protocol=policy,deadlines_s=[2.5,2.75,3.375],route=short["route"],goals_m=[first["goal_m"],short["goal_m"]],
                references_sha256=[digest([s["reference_q_rad"] for s in r["trace"]]) for r,b in sources],
                short_metrics=[metrics(r,b) for r,b in sources],short_release=short["release_checks"],short_pass=short["new_task_pass"],
                nominal_metrics=[metrics(r,b) for r,b in zip(runs,beams)],nominal_runs=runs,
                nominal_release=checks,nominal_hold_stock=hold_stock,nominal_second_stock=second_stock,
                nominal_second_status=beams[-1]["status"] if released else "blocked_by_release_gate",
                nominal_pass=released and beams[-1]["status"]=="pass" and runs[-1]["clipped_commands"]==0
                and all(p["status"]=="positive_gap" for s in second_stock for p in s["pairs"]))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
