"""Release once at the end of a fixed hold and execute the original second-leg reference."""
import json
import numpy as np
from . import embodiment_detour_terminal_hold as hold

HOLD_SHA = "aefbd8916a780a57040ff9b613322ae708d4685b07ce62c6939d1eb6acb233e6"
HOLD_PATH = hold.residual.SOURCE_PATH.with_name("embodiment-detour-terminal-hold-v1.json")


def release_checks(h):
    run=h["run"]
    trace=run["trace"]
    expected=list(range(9))
    return dict(clock=[r["time_s"] for r in trace]==[i/32 for i in expected] and h["hold_ticks"]==8,
                completed=run["completed"] and run["stop"] is None,
                tracking=bool(trace) and trace[-1]["task_error_m"]<=h["protocol"]["goal_limit_m"],
                unclipped=run["clipped_commands"]==0,
                stress=h["beam"]["checks"]["stress_pa"] is True,
                displacement=h["beam"]["checks"]["displacement_m"] is True,
                clearance=[s["hold_tick"] for s in h["stock"]]==expected and all(
                    len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in h["stock"]))


def audit():
    replay=hold.residual.previous.parent.prior
    pinned=replay.DYNAMICS.paired.bundle.pinned
    h=pinned(HOLD_PATH,HOLD_SHA)
    source=pinned(hold.residual.SOURCE_PATH,hold.residual.SOURCE_SHA)
    second=source["rows"][1]
    if (h["identities"]!=source["identities"] or h["source_sha256"]!=hold.residual.SOURCE_SHA
        or second["reference_knots"][0]!=h["reference_q_rad"] or second["periods"]!=[20]):
        raise ValueError("Reference or plant differs")
    checks=release_checks(h)
    result=dict(schema="daedalus.detour_hold_release.v1",hold_sha256=HOLD_SHA,source_sha256=h["source_sha256"],
                identities=h["identities"],route=h["route"],protocol=h["protocol"],original_first_deadline_s=2.5,
                original_first_status=h["entry_deadline_status"],original_second_status=second["status"],
                release_task_time_s=2.75,final_deadline_s=3.375,release_checks=checks,released=all(checks.values()),
                goal_m=second["goal_m"],reference_knots=second["reference_knots"],
                frozen_command=second["frozen_policy_command"],frozen_request=second["frozen_policy_request"],
                run=None,beam=None,stock=None,new_task_pass=False)
    if not result["released"]:
        return result
    stock=replay.ticks.parent.stock
    digest=replay.ticks.parent.digest
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    design=digest(arm.model_dump(mode="json"))
    if design!=source["identities"]["plant"]:
        raise ValueError("Release plant mismatch")
    last=h["run"]["trace"][-1]
    run=replay.execute(arm,np.array(last["q_rad"]),np.array(last["qd_rad_s"]),
                       second["reference_knots"],[20],second["goal_m"])
    beam=replay.SCHEDULE.parent.beam.evaluate(arm,run,h["protocol"]["stress_limit_pa"],h["protocol"]["displacement_limit_m"])
    kernel=stock.geometry.cad.require_kernel()
    poses=[]
    for i,s in enumerate(run["trace"]):
        pairs=[p for p in stock.geometry.contacts(arm,s["q_rad"],kernel) if not p["adjacent"]]
        poses.append(dict(tick=i,task_time_s=2.75+i/32,state_id=digest([design,s["q_rad"]]),pairs=pairs))
    if poses[0]["state_id"]!=h["stock"][-1]["state_id"] or poses[0]["pairs"]!=h["stock"][-1]["pairs"]:
        raise ValueError("Release CAD discontinuity")
    result.update(run=run,beam=beam,stock=poses,new_task_pass=run["completed"] and beam["status"]=="pass"
                  and run["clipped_commands"]==0 and all(p["status"]=="positive_gap" for s in poses for p in s["pairs"]))
    return result


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
