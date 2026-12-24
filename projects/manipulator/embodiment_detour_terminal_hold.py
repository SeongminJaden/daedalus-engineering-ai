"""Continue the missed detour endpoint for eight fixed control periods without releasing leg two."""
import json
import math
from core.assembly import forward_kinematics
import numpy as np
from . import embodiment_detour_terminal_residual as residual

HOLD_TICKS = 8


def audit():
    replay = residual.previous.parent.prior
    source = replay.DYNAMICS.paired.bundle.pinned(residual.SOURCE_PATH, residual.SOURCE_SHA)
    first, second = source["rows"]
    last = first["run"]["trace"][-1]
    if (last["time_s"] != 2.5 or last["command"] is not None or first["status"] != "fail"
            or second["status"] != "blocked_by_prior_waypoint" or second["run"] is not None):
        raise ValueError("Unexpected terminal source state")
    stock = replay.ticks.parent.stock
    digest = replay.ticks.parent.digest
    arm = stock._changed_forearm_length(stock.build_arm(), -.02)
    arm.link("base_column").genome.section.outer_height_m = .15
    if digest(arm.model_dump(mode="json")) != source["identities"]["plant"]:
        raise ValueError("Wrong plant")
    qref = first["reference_knots"][-1]
    if qref != last["reference_q_rad"]:
        raise ValueError("Terminal reference differs")
    q, v = np.array(last["q_rad"]), np.array(last["qd_rad_s"])
    trace, clips, stop = [], 0, None
    for tick in range(HOLD_TICKS+1):
        error = math.dist(forward_kinematics(arm,q).tool_position(),first["goal_m"])
        sample = dict(time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=qref,
                      task_error_m=error,command=None)
        trace.append(sample)
        if tick == HOLD_TICKS:
            break
        servo = replay.SCHEDULE.servo
        requested = servo.requested_torque(arm,q,v,servo.KP*(qref-q)-servo.KD*v)
        if not np.isfinite(requested).all():
            stop = dict(tick=tick,reason="nonfinite_command")
            break
        applied = np.clip(requested,-4.,4.)
        clipped = np.flatnonzero(requested!=applied).tolist()
        clips += bool(clipped)
        sample["command"] = dict(requested_nm=requested.tolist(),applied_nm=applied.tolist(),clipped_joints=clipped)
        for substep in range(1,9):
            q,v = servo.midpoint_step(arm,q,v,applied,1/256)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=substep,reason="nonfinite_or_travel")
                break
        if stop:
            break
    run = dict(trace=trace,stop=stop,completed=stop is None,cap_nm=4.,clipped_commands=clips,
               goal_pass=error<=.001 if stop is None else None,
               terminal_task_error_m=error if stop is None else None)
    limits = source["original_protocol"]
    beam = replay.SCHEDULE.parent.beam.evaluate(arm,run,limits["stress_limit_pa"],limits["displacement_limit_m"])
    kernel = stock.geometry.cad.require_kernel()
    poses = []
    for tick,s in enumerate(run["trace"]):
        pairs=[p for p in stock.geometry.contacts(arm,s["q_rad"],kernel) if not p["adjacent"]]
        poses.append(dict(hold_tick=tick,task_time_s=2.5+s["time_s"],state_id=digest(
            [source["identities"]["plant"],s["q_rad"]]),pairs=pairs))
    if poses[0]["pairs"] != source["achieved_stock"][-1]["pairs"]:
        raise ValueError("Initial stock parity failure")
    return dict(schema="daedalus.detour_terminal_hold.v1",source_sha256=residual.SOURCE_SHA,
                identities=source["identities"],route=source["route"],protocol=limits,
                inherited_terminal_row_sha256=digest(last),reference_q_rad=qref,goal_m=first["goal_m"],
                entry_deadline_s=2.5,entry_deadline_status=first["status"],second_leg_status=second["status"],
                hold_ticks=HOLD_TICKS,run=run,beam=beam,stock=poses,
                within_goal_hold_ticks=[i for i,s in enumerate(run["trace"]) if s["task_error_m"]<=limits["goal_limit_m"]])


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
