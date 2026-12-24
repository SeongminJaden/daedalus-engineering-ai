"""Advance an accepted shelf branch to the second registered site without resetting the plant."""
import json

import numpy as np
from . import embodiment_site_fold_shelf_transfer as first

SOURCE=first.ARCHIVE
SHA="51d16f81b9e33993d0ae1c8b75139db9bfb8cfa340c21bead0d2fe41ce7c1409"
ARCHIVE=SOURCE.with_name("embodiment-site-fold-shelf-handoff-v1.json")


def audit():
    sites=first.timing.prior.via.direct.postures.sites
    short=sites.short
    loaded=short.loaded
    pin=loaded.replay.DYNAMICS.paired.bundle.pinned
    src=pin(SOURCE,SHA)
    tasks=pin(first.TASK_FILE,first.TASK_SHA)
    task,=[r for r in tasks["records"] if r["record_id"]==src["source_record_id"]]
    arm,*_=short.sources()
    goals=task["target_base_m"][:2]
    if (src["schema"]!="daedalus.site_fold_shelf_transfer.v1" or task["split"]!=src["split"] or task["split"]!="held_out"
        or src["goal_m"]!=goals[0] or goals[1]!=[.48,.22,-.04] or src["source_task_id"]!=task["task_id"]
        or src["design_sha256"]!=loaded.digest(arm.model_dump(mode="json")) or src["payload_kg"]!=loaded.MASS
        or src["periods"]!=[36,60] or src["deadline_s"]!=3.):
        raise ValueError("Mismatched shelf transfer source")
    measure=short.schedule.stock_evaluator(arm)
    rows=[]
    for branch in src["runs"]:
        row=dict(name=branch["name"],first_pass=branch["passes"],first_metrics=branch["metrics"],
                 first_trace_sha256=loaded.digest(branch["run"]["trace"]),ik=None,run=None,stock=None,passes=False)
        rows.append(row)
        if not branch["passes"]:
            row["status"]="blocked_by_first_site"
            continue
        last=branch["run"]["trace"][-1]
        q,v=map(np.array,(last["q_rad"],last["qd_rad_s"]))
        old_ref=last["reference_q_rad"]
        ik=sites.ik.solve_position(arm,goals[1],q,.0001,[4.]*6,70,2700.)
        row.update(ik=ik,handoff_q_rad=q.tolist(),handoff_qd_rad_s=v.tolist(),handoff_reference_rad=old_ref)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            row["status"]="blocked_by_second_ik"
            continue
        end=np.array(ik["retarget_q_rad"])
        via=np.array(old_ref)+.375*(end-old_ref)
        if branch["name"]=="fold":
            via[4]-=1.
        knots=[old_ref,via.tolist(),end.tolist()]
        row["knots"]=knots
        if not arm.within_limits(via,tol=0.):
            row["status"]="via_outside_limits"
            continue
        refs=[dict(time_s=i/32,reference_q_rad=loaded.reference(knots,src["periods"],i)[0].tolist()) for i in range(97)]
        run,beam=loaded.phase(arm,q,v,knots,src["periods"],goals[1],refs,src["limits"])
        stock=[]
        for state in run["trace"]:
            pairs=measure(state)["pairs"]
            stock.append(dict(tick=state["tick"],global_time_s=3+state["time_s"],count=len(pairs),
                              min_gap_mm=min(p["distance_mm"] for p in pairs),pairs_sha256=loaded.digest(pairs),
                              failures=[p for p in pairs if p["status"]!="positive_gap"]))
        clear=all(s["count"]==10 and not s["failures"] for s in stock)
        checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                    sampled_stock_clear=clear if run["completed"] or not clear else None)
        row.update(run=run,metrics=short.parent.metrics(run,beam),effort=first.timing.effort(run),stock=stock,
                   reference_sha256=loaded.digest(refs),checks=checks,passes=all(x is True for x in checks.values()),
                   status="completed" if run["completed"] else "plant_stop")
    return dict(schema="daedalus.site_fold_shelf_handoff.v1",source_sha256=SHA,task_sha256=first.TASK_SHA,
                **{k:src[k] for k in ("design_sha256","source_task_id","source_record_id","task","split","payload_kg",
                                       "periods","controller_hz","plant_hz","kp","kd","limits")},
                goals_m=goals,site_indices=[0,1],absolute_deadlines_s=[3.,6.],rows=rows)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
