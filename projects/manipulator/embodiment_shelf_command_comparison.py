"""Compare frozen-clone versus authored goal commands in the same shelf tracking plant."""
import json
from . import embodiment_shelf_morphology_decision as decision
from . import embodiment_shelf_second_retime as second
from . import embodiment_shelf_third_retime as third

SHA = "e136607dee330c36ca44fbc1e433c92e1dc221d2b24984387382fd580537346e"
ARCHIVE = decision.ARCHIVE.with_name("embodiment-shelf-command-comparison-v1.json")
pin = decision.matched.first.source.prior.bundle.pinned
digest = decision.sequence.loaded.digest


def audit():
    screening=pin(decision.ARCHIVE,SHA)
    entry=decision.matched.first.source.prior.entry
    files=[(decision.ARCHIVE,SHA),(second.handoff.SOURCE,second.handoff.SHA),
           (second.ARCHIVE,third.third.SHA),(third.ARCHIVE,entry.COMPLETION_SHA)]
    first,mid,last=[pin(p,sha) for p,sha in files[1:]]
    short,nominal=screening["designs"]
    rows=screening["outcomes"]["short_control"]["rows"]
    goals=[r["goal_m"] for r in rows]
    clock=screening["deadlines_s"]
    shared=("source_task_id","source_record_id","split","task","controller_hz","plant_hz","payload_kg","kp","kd")
    if (any(d[k]!=screening[k] for d in (first,mid,last) for k in shared)
            or any(d["limits"]!=screening["simulation_limits"] or d["design_sha256"]!=short["design_sha256"] for d in (first,mid,last))
            or first["start_q_rad"]!=screening["common_seed_rad"] or first["start_qd_rad_s"]!=[0.]*6
            or [first["goal_m"]]!=goals[:1] or mid["goals_m"]!=goals[:2] or last["goals_m"]!=goals
            or first["deadline_s"]!=clock[0] or mid["absolute_deadlines_s"]!=clock[:2] or last["absolute_deadlines_s"]!=clock
            or mid["first_source_sha256"]!=second.handoff.SHA or last["predecessor_sha256"]!=third.third.SHA):
        raise ValueError("Mismatched task, short arm, start, controller or deadlines")
    fold,=[r for r in first["runs"] if r["name"]=="fold"]
    for end,start in ((fold["run"]["trace"][-1],mid["start"]),(mid["final"],last["start"])):
        if any(end[k]!=start[k] for k in ("q_rad","qd_rad_s","reference_q_rad")):
            raise ValueError("Authored reference or plant state reset")
    authored=[]
    for i,d in enumerate((fold,mid,last)):
        m=d["metrics"]
        authored.append(dict(site=i,goal_m=goals[i],absolute_deadline_s=clock[i],
            trace_sha256=d["trace_sha256"] if i else digest(d["run"]["trace"]),
            source_status="passed" if all(v is True for v in d["checks"].values()) else "failed",
            checks=d["checks"],metrics=dict(task_error_m=m["error_m"],requested_torque_nm=m["peak_requested_nm"],
            stress_pa=m["peaks"]["stress_pa"]["stress_pa"],tip_displacement_m=m["peaks"]["displacement_m"]["displacement_m"],
            min_gap_mm=d["stock"]["min_gap_mm"] if i else min(s["min_gap_mm"] for s in d["stock"]))))
    evidence={**{k:v["rows"] for k,v in screening["outcomes"].items()},"short_authored":authored}
    seen=set()
    for group in evidence.values():
        for row in group:
            sha=row["trace_sha256"]
            if sha is not None:
                if sha in seen:
                    raise ValueError("Execution duplicated in evidence table")
                seen.add(sha)
    comparisons=[]
    for design in (short,nominal):
        for protocol,group in design["protocols"].items():
            has_control=design["design"]=="short"
            differences=[]
            for a,b in zip(evidence[group],authored,strict=True):
                if a["goal_m"]!=b["goal_m"] or a["absolute_deadline_s"]!=b["absolute_deadline_s"]:
                    raise ValueError("Checkpoint mismatch")
                differences.append({k:a["metrics"][k]-b["metrics"][k] for k in b["metrics"]}
                                   if has_control and a["metrics"] and all(isinstance(v,(float,int)) for v in a["metrics"].values()) else None)
            comparisons.append(dict(design=design["design"],design_sha256=design["design_sha256"],initialization=protocol,
                frozen_rows=group,authored_rows="short_authored" if has_control else None,
                authored_coverage="observed" if has_control else "unassessed_no_matching_execution",
                frozen_minus_authored=differences))
    return dict(schema="daedalus.shelf_command_comparison.v1",sources={p.name:s for p,s in files},
                **{k:screening[k] for k in shared},policy_sha256=screening["policy_sha256"],deadlines_s=clock,
                limits=screening["screen_limits"],comparisons=comparisons,evidence=evidence,distinct_executed_legs=len(seen))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
