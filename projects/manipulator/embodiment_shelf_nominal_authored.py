"""Matched 3 s authored-command diagnostic from the nominal shelf arm's overlapping start."""
import json
from core.assembly import forward_kinematics
from . import embodiment_shelf_command_comparison as comparison

SHA = "bdddb5fd55360e6e59ff5910a9a7a16ba384b23736a54956d11f193e68933f88"
ARCHIVE = comparison.ARCHIVE.with_name("embodiment-shelf-nominal-authored-v1.json")
matched = comparison.decision.matched


def audit():
    history=comparison.pin(comparison.ARCHIVE,SHA)
    src=comparison.pin(matched.ARCHIVE,comparison.decision.MATCHED_SHA)
    arm=matched.sequence.loaded.assembly()
    clone=src["rows"][0]
    frozen=clone["run"]
    q=src["initialization"]["ik"]["retarget_q_rad"]
    goal=src["goals_m"][0]
    if (any(history[k]!=src[k] for k in ("source_task_id","source_record_id","task","split","policy_sha256","kp","kd",
                                         "controller_hz","plant_hz","deadlines_s","payload_kg"))
        or history["limits"]!=dict(min_gap_mm=0.,requested_torque_nm=src["limits"]["torque_cap_nm"],
                                   stress_pa=src["limits"]["stress_limit_pa"],task_error_m=src["limits"]["goal_limit_m"],
                                   tip_displacement_m=src["limits"]["displacement_limit_m"])
        or history["evidence"]["nominal_tcp_start"][0]["trace_sha256"]!=frozen["trace_sha256"]
        or clone["status"]!="failed" or not src["initialization"]["matched"] or q!=frozen["start"]["q_rad"]
        or src["common_start_velocity_rad_s"]!=frozen["start"]["qd_rad_s"]
        or src["nominal_design_sha256"]!=matched.previous.digest(arm.model_dump(mode="json"))
        or forward_kinematics(arm,q).tool_position().tolist()!=clone["request"]["tool_xyz"]
        or clone["goal_m"]!=goal or src["deadlines_s"]!=[3.,7.5,12.]):
        raise ValueError("Incompatible nominal branch, initial state, controller, task or clock")
    pairs=matched.sequence.sites.short.schedule.stock_evaluator(arm)(dict(tick=0,q_rad=q))["pairs"]
    failed=[p for p in pairs if p["status"]!="positive_gap"]
    if not failed or failed!=[v["pair"] for v in frozen["stock"]["failures"] if v["tick"]==0]:
        raise ValueError("Expected archived initial stock overlap")
    protocol=dict(goal_m=goal,ik_seed_q_rad=clone["planner_seed_rad"],start_q_rad=q,
                  start_qd_rad_s=src["common_start_velocity_rad_s"],periods=[36,60],limits=src["limits"])
    # The common runner accepts an XYZ target; this command comes directly from the task.
    run=matched.first.execute(arm,protocol,dict(status="issued",command_target_xyz_m=goal))
    paired=None
    if "metrics" in run:
        if any(run["start"][k]!=frozen["start"][k] for k in ("q_rad","qd_rad_s","reference_q_rad")):
            raise ValueError("Mismatched simulated initial state")
        def metrics(row):
            m=row["metrics"]
            return dict(goal_error_m=m["error_m"],peak_requested_nm=m["peak_requested_nm"],clips=m["clips"],
                        peak_stress_pa=m["peaks"]["stress_pa"]["stress_pa"],tip_displacement_m=m["peaks"]["displacement_m"]["displacement_m"],
                        min_gap_mm=row["stock"]["minimum_mm"],failed_pairs=len(row["stock"]["failures"]))
        a,b=metrics(run),metrics(frozen)
        paired=dict(authored=a,clone=b,authored_minus_clone={k:a[k]-b[k] for k in a},clone_trace_sha256=frozen["trace_sha256"])
    return dict(schema="daedalus.shelf_nominal_authored.v1",sources={comparison.ARCHIVE.name:SHA,matched.ARCHIVE.name:comparison.decision.MATCHED_SHA},
                **{k:src[k] for k in ("source_task_id","source_record_id","task","split","policy_sha256","nominal_design_sha256",
                                       "kp","kd","controller_hz","plant_hz","payload_kg","limits","deadlines_s")},
                initialization=dict(q_rad=q,qd_rad_s=src["common_start_velocity_rad_s"],valid_stock=False,failed_pairs=failed),
                command_source="authored Cartesian goal",protocol=protocol,clone_command_m=clone["decision"]["command_target_xyz_m"],
                rows=[dict(site=0,status="diagnostic_from_invalid_start",goal_m=goal,run=run,paired=paired)]+
                     [dict(site=i,status="blocked_by_predecessor",goal_m=g,run=None,paired=None) for i,g in enumerate(src["goals_m"][1:],1)],
                route_eligible=False)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
