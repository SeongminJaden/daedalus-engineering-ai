"""Select among observed shelf designs under two specified initialization protocols."""
import json
import math
from . import embodiment_shelf_clone_matched_start as matched

joint = matched.previous
sequence = joint.sequence
MATCHED_SHA = "6229e159501bc1b89eb1137ab791bc32c985db60831b2f3c4b79e340d5396c5d"
ARCHIVE = matched.ARCHIVE.with_name("embodiment-shelf-morphology-decision-v1.json")
CAPS = dict(task_error_m=.001,requested_torque_nm=4.,stress_pa=100000.,tip_displacement_m=.5e-6,min_gap_mm=0.)


def validate_caps(caps):
    if set(caps)!=set(CAPS) or any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in caps.values()):
        raise ValueError("Supply finite nonnegative limits in all five registered units")


def screen(rows,goals,deadlines,caps):
    validate_caps(caps)
    if len(rows)!=3 or len(goals)!=3 or len(deadlines)!=3 or deadlines!=[3.,7.5,12.]:
        raise ValueError("Expected all three sites on the registered clock")
    result=[]
    for i,(row,goal,end) in enumerate(zip(rows,goals,deadlines,strict=True)):
        if row["site"]!=i or row["goal_m"]!=goal:
            raise ValueError("Mismatched shelf site")
        run=row["run"]
        issued=row["decision"] is not None and row["decision"]["status"]=="issued"
        out=dict(site=i,goal_m=goal,absolute_deadline_s=end,source_status=row["status"],issued=issued,
                 trace_sha256=None,metrics=None,checks=None,reasons=[])
        result.append(out)
        if not issued or run is None or "metrics" not in run:
            out["reasons"]=[row["status"] if row["status"]!="passed" else "missing_execution"]
            continue
        m,st=run["metrics"],run["stock"]
        values=dict(task_error_m=run.get("achieved_to_goal_m"),requested_torque_nm=m.get("peak_requested_nm"),
                    stress_pa=m.get("peaks",{}).get("stress_pa",{}).get("stress_pa"),
                    tip_displacement_m=m.get("peaks",{}).get("displacement_m",{}).get("displacement_m"),min_gap_mm=st.get("minimum_mm"))
        def assess(k):
            v=values[k]
            if type(v) not in (int,float) or not math.isfinite(v) or v<0:
                return None
            return v>caps[k] if k=="min_gap_mm" else v<=caps[k]
        checks={k:assess(k) for k in values}
        checks.update(source_pass=row["status"]=="passed" and run["passes"] is True,completed=run["checks"]["completed"] and m["stop"] is None,
                      unclipped=m["clips"]==0,stock_coverage=st["count"]==10*(1+round((end-(deadlines[i-1] if i else 0))*32)),
                      stock_clear=not st["failures"])
        out.update(trace_sha256=run["trace_sha256"],metrics=values,checks=checks,
                   reasons=[k for k,v in checks.items() if v is not True])
    return dict(rows=result,eligible=all(not row["reasons"] for row in result))


def audit(caps=None):
    caps=dict(CAPS if caps is None else caps)
    pin=matched.first.source.prior.bundle.pinned
    short=pin(sequence.ARCHIVE,joint.SHA)
    common=pin(joint.ARCHIVE,matched.SHA)
    cart=pin(matched.ARCHIVE,MATCHED_SHA)
    shared=("policy_sha256","task","source_task_id","source_record_id","split","controller_hz","plant_hz","kp","kd","payload_kg","limits")
    if (any(short[k]!=common[k] or short[k]!=cart[k] for k in shared)
            or common["sources"][sequence.ARCHIVE.name]!=joint.SHA or cart["sources"][joint.ARCHIVE.name]!=matched.SHA
            or common["short"]!=cart["short"] or common["nominal"]!=cart["original_nominal"]
            or short["design_sha256"]!=common["short"]["design_sha256"]
            or common["nominal"]["design_sha256"]!=cart["nominal_design_sha256"]
            or short["absolute_deadlines_s"]!=common["deadlines_s"] or cart["deadlines_s"]!=common["deadlines_s"]
            or common["common_seed_rad"]!=cart["common_seed_rad"] or common["common_start_velocity_rad_s"]!=cart["common_start_velocity_rad_s"]
            or not cart["initialization"]["matched"] or cart["initialization"]["target_tcp_m"]!=common["short"]["start_tcp_m"]):
        raise ValueError("Incompatible design, policy, task, split, initialization or clock")
    goals,clock=cart["goals_m"],common["deadlines_s"]
    outcomes={name:screen(rows,goals,clock,caps) for name,rows in (
        ("short_control",short["rows"]),("nominal_joint_start",common["nominal"]["rows"]),("nominal_tcp_start",cart["rows"]))}
    designs=[]
    for name,sha,refs in (("short",short["design_sha256"],["short_control","short_control"]),
                          ("nominal",cart["nominal_design_sha256"],["nominal_joint_start","nominal_tcp_start"])):
        designs.append(dict(design=name,design_sha256=sha,protocols=dict(zip(("common_joint","matched_tcp"),refs)),
                            eligible=all(outcomes[ref]["eligible"] for ref in refs)))
    eligible=[d["design"] for d in designs if d["eligible"]]
    return dict(schema="daedalus.shelf_morphology_decision.v1",sources={sequence.ARCHIVE.name:joint.SHA,
                joint.ARCHIVE.name:matched.SHA,matched.ARCHIVE.name:MATCHED_SHA},scope="Observed three-site shelf execution from prescribed starts",
                **{k:short[k] for k in shared if k!="limits"},simulation_limits=short["limits"],screen_limits=caps,
                common_seed_rad=common["common_seed_rad"],matching_residual_m=cart["initialization"]["residual_m"],
                deadlines_s=clock,outcomes=outcomes,designs=designs,eligible=eligible,sole_eligible=eligible[0] if len(eligible)==1 else None,
                preparation_feasibility=None,hardware_qualification=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
