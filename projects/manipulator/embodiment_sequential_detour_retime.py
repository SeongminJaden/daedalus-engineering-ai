"""Replay the unchanged planner detour with one doubled first leg; retain original clocks."""
import json
import numpy as np
from . import embodiment_sequential_detour_replay as prior

SOURCE_SHA = "fb2953c855c85fe2882637a4c6ca2f8d18fe1ce1e48f2362659e731759b38814"
SOURCE_PATH = prior.SOURCE_PATH.with_name("embodiment-sequential-detour-replay-v1.json")
PERIODS = ((8,12,20),(20,))


def audit():
    old=prior.DYNAMICS.paired.bundle.pinned(SOURCE_PATH,SOURCE_SHA)
    stock=prior.ticks.parent.stock
    digest=prior.ticks.parent.digest
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    if digest(arm.model_dump(mode="json"))!=old["identities"]["plant"]:
        raise ValueError("Plant mismatch")
    q=np.array(old["rows"][0]["reference_knots"][0])
    v=np.zeros(6)
    kernel=stock.geometry.cad.require_kernel()
    rows,poses=[],[]
    for i,(ref,periods) in enumerate(zip(old["rows"],PERIODS,strict=True)):
        start_tick=40*i
        blocked=bool(rows) and rows[-1]["status"]!="pass"
        row=dict(goal_m=ref["goal_m"],reference_knots=ref["reference_knots"],periods=periods,
                 frozen_policy_request=ref["frozen_policy_request"],frozen_policy_command=ref["frozen_policy_command"],
                 original_deadline_s=ref["deadline_s"],relaxed_deadline_s=(start_tick+sum(periods))/32,
                 status="blocked_by_prior_waypoint",original_detour_status=ref["status"],
                 original_detour_error_m=ref["run"] and ref["run"]["terminal_task_error_m"],
                 original_detour_clips=ref["run"] and ref["run"]["clipped_commands"],
                 original_detour_peaks=ref["beam"] and ref["beam"]["peaks"],run=None,beam=None)
        rows.append(row)
        if blocked:
            continue
        run=prior.execute(arm,q,v,ref["reference_knots"],periods,ref["goal_m"])
        beam=prior.SCHEDULE.parent.beam.evaluate(arm,run,1e5,.5e-6)
        row.update(run=run,beam={k:w for k,w in beam.items() if k!="samples"},
                   status=beam["status"] if run["completed"] else "stopped")
        for j,s in enumerate(run["trace"]):
            if i and j==0:
                continue
            pairs=[p for p in stock.geometry.contacts(arm,s["q_rad"],kernel) if not p["adjacent"]]
            tick=start_tick+j
            poses.append(dict(tick=tick,time_s=tick/32,state_id=digest([old["identities"]["plant"],s["q_rad"]]),pairs=pairs))
        q,v=map(np.array,(run["trace"][-1]["q_rad"],run["trace"][-1]["qd_rad_s"]))
    trace=rows[0]["run"]["trace"]
    return dict(schema="daedalus.sequential_detour_retime.v1",source_sha256=SOURCE_SHA,
                optimizer_sha256=old["optimizer_sha256"],route=old["route"],identities=old["identities"],
                original_protocol=old["protocol"],first_reference_completion_s=1.25,
                first_goal_error_at_original_deadline_m=trace[20]["task_error_m"] if len(trace)>20 else None,
                rows=rows,achieved_stock=poses)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
