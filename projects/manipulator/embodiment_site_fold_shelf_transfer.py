"""Retarget the fixed three-second wrist-fold protocol to shelf_lift waypoint zero."""
import json
import numpy as np
from . import embodiment_detour_site_fold_retime as timing
from . import embodiment_cartesian_path_transfer as registry

SOURCE=timing.ARCHIVE
SHA="d7f1951cbf10c51e01eea5bc5c33255de3e84393036537df4f8082a084526564"
TASK_FILE=SOURCE.with_name("embodiment-cartesian-path-transfer-v1.json")
TASK_SHA="2739847ba1c13419a4c2532e67f85bfeb0882f036623938d7a0f9cc57c6bf4ec"
ARCHIVE=SOURCE.with_name("embodiment-site-fold-shelf-transfer-v1.json")


def audit():
    sites=timing.prior.via.direct.postures.sites
    short=sites.short
    loaded=short.loaded
    pin=loaded.replay.DYNAMICS.paired.bundle.pinned
    original=pin(SOURCE,SHA)
    tasks=pin(TASK_FILE,TASK_SHA)
    site,=[r for r in tasks["records"] if r["task"]=="shelf_lift" and r["forearm_delta_m"]==-.02]
    goal=site["target_base_m"][0]
    arm,*_=short.sources()
    initial=original["run"]["trace"][0]
    start=original["knots"][0]
    ik_seed=dict(timing.prior.via.direct.postures.precedent.seeds(start))["elbow_reflected"]
    if (start!=initial["q_rad"] or original["passes"] is not True or loaded.digest(arm.model_dump(mode="json"))!=original["design_sha256"]
        or original["periods"]!=[36,60] or original["payload_kg"]!=loaded.MASS or initial["qd_rad_s"]!=[0.]*6
        or site["split"]!="held_out" or registry._digest([site["task"],site["split"],site["target_base_m"]])!=site["task_id"]
        or goal!=[.48,.17,-.04] or goal==original["goal_m"]):
        raise ValueError("Transfer identity mismatch")
    ik=sites.ik.solve_position(arm,goal,ik_seed,.0001,[4.]*6,70,2700.)
    report=dict(schema="daedalus.site_fold_shelf_transfer.v1",source_sha256=SHA,task_file_sha256=TASK_SHA,
                task=site["task"],split=site["split"],source_task_id=site["task_id"],source_record_id=site["record_id"],
                site_index=0,goal_m=goal,target_id=registry._digest(["arm_base","m",goal]),original_target_id=original["target_id"],
                **{k:original[k] for k in ("design_sha256","payload_kg","periods","deadline_s","limits","controller_hz","plant_hz","kp","kd")},
                start_q_rad=start,start_qd_rad_s=initial["qd_rad_s"],ik_seed_q_rad=ik_seed,ik=ik,runs=[])
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        report["status"]="blocked_by_ik"
        return report
    end=np.asarray(ik["retarget_q_rad"])
    mid=np.array(start)+(3/8)*(end-start)
    measure=short.schedule.stock_evaluator(arm)
    for name,offset in (("direct",0.),("fold",-1.)):
        via=mid.copy()
        via[4]+=offset
        knots=[start,via.tolist(),end.tolist()]
        if not arm.within_limits(via,tol=0.):
            report["runs"].append(dict(name=name,status="via_outside_limits",knots=knots,passes=False))
            continue
        ref=[dict(time_s=t/32,reference_q_rad=loaded.reference(knots,timing.PERIODS,t)[0].tolist()) for t in range(97)]
        run,beam=loaded.phase(arm,np.array(start),np.zeros(6),knots,timing.PERIODS,goal,ref,report["limits"])
        stock=[measure(row) for row in run["trace"]]
        clear=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stock)
        checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                    sampled_stock_clear=clear if run["completed"] or not clear else None)
        # The archive keeps the trace, all failed stock pairs, and each pose's limiting gap.
        compact=[dict(tick=s["hold_tick"],pair_count=len(s["pairs"]),min_gap_mm=min(p["distance_mm"] for p in s["pairs"]),
                      failures=[p for p in s["pairs"] if p["status"]!="positive_gap"],pairs_sha256=loaded.digest(s["pairs"])) for s in stock]
        report["runs"].append(dict(name=name,status="completed" if run["completed"] else "stopped",knots=knots,
            reference_sha256=loaded.digest(ref),run=run,metrics=short.parent.metrics(run,beam),effort=timing.effort(run),
            stock=compact,beam_samples_sha256=loaded.digest(beam["samples"]),checks=checks,passes=all(v is True for v in checks.values())))
    report["status"]="evaluated"
    return report


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
