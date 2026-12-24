"""Versioned normalized synthetic shelf episode evidence from immutable local reports."""
import argparse
import json
from pathlib import Path
from . import embodiment_shelf_nominal_authored as diagnostic

comparison=diagnostic.comparison
decision=comparison.decision
SHA="4cee60043024f86c101b54b62a331b9895ffdfaddeacc1f4d517c19b09aad66b"
ARCHIVE=diagnostic.ARCHIVE.with_name("embodiment-shelf-episode-evidence-v1.json")
digest=diagnostic.matched.previous.digest


def export():
    files=((decision.ARCHIVE,comparison.SHA),(comparison.ARCHIVE,diagnostic.SHA),(diagnostic.ARCHIVE,SHA))
    dec,comp,diag=[comparison.pin(p,s) for p,s in files]
    common=("source_task_id","source_record_id","task","split","policy_sha256","controller_hz","plant_hz","kp","kd","payload_kg","deadlines_s")
    if (any(dec[k]!=comp[k] or dec[k]!=diag[k] for k in common)
            or diag["sources"][comparison.ARCHIVE.name]!=diagnostic.SHA or comp["sources"][decision.ARCHIVE.name]!=comparison.SHA
            or any(comp["evidence"][k]!=v["rows"] for k,v in dec["outcomes"].items())
            or diag["initialization"]["valid_stock"] or not diag["initialization"]["failed_pairs"]
            or diag["nominal_design_sha256"]!=dec["designs"][1]["design_sha256"]
            or diag["rows"][0]["paired"]["clone_trace_sha256"]!=comp["evidence"]["nominal_tcp_start"][0]["trace_sha256"]):
        raise ValueError("Mismatched episode provenance")
    goals=[r["goal_m"] for r in comp["evidence"]["short_control"]]
    group=digest([dec["source_task_id"],dec["source_record_id"],dec["common_seed_rad"]])
    episodes=[]
    executions={}
    for design in dec["designs"]:
        short=design["design"]=="short"
        initializations=[("common_joint","matched_tcp")] if short else [("common_joint",),("matched_tcp",)]
        for protocols in initializations:
            key=design["protocols"][protocols[0]]
            for method in ("frozen_clone","authored_goal"):
                episode_id=digest([group,design["design_sha256"],protocols,method])
                steps=[]
                for i,goal in enumerate(goals):
                    metrics=trace=None
                    diagnostic_start=not short and protocols==("matched_tcp",) and i==0
                    if method=="frozen_clone" or short:
                        name=key if method=="frozen_clone" else "short_authored"
                        row=comp["evidence"][name][i]
                        if row["goal_m"]!=goal or row["site"]!=i or row["absolute_deadline_s"]!=dec["deadlines_s"][i]:
                            raise ValueError("Mismatched checkpoint")
                        trace,metrics=row["trace_sha256"],row["metrics"]
                        status=row["source_status"]
                        pointer=[comparison.ARCHIVE.name,"evidence",name,i]
                    elif protocols==("matched_tcp",):
                        row=diag["rows"][i]
                        if row["goal_m"]!=goal or row["site"]!=i:
                            raise ValueError("Authored diagnostic goal mismatch")
                        status=row["status"]
                        pointer=[diagnostic.ARCHIVE.name,"rows",i]
                        if row["run"]:
                            trace=row["run"]["trace_sha256"]
                            m=row["paired"]["authored"]
                            metrics=dict(task_error_m=m["goal_error_m"],requested_torque_nm=m["peak_requested_nm"],
                                stress_pa=m["peak_stress_pa"],tip_displacement_m=m["tip_displacement_m"],min_gap_mm=m["min_gap_mm"])
                    else:
                        status="unassessed_no_matching_execution"
                        pointer=[comparison.ARCHIVE.name,"comparisons",next(j for j,c in enumerate(comp["comparisons"])
                            if c["design"]=="nominal" and c["initialization"]=="common_joint")]
                    if trace is not None:
                        if trace in executions or metrics is None:
                            raise ValueError("Duplicate or incomplete trace")
                        category="diagnostic_invalid_start" if diagnostic_start else "observed"
                        executions[trace]=dict(episode_id=episode_id,site=i,metrics=metrics,source_pointer=pointer)
                    else:
                        category={"abstained":"abstained","blocked_by_predecessor":"blocked",
                                  "unassessed_no_matching_execution":"unassessed"}[status]
                    steps.append(dict(site=i,evidence=category,source_status=status,execution_id=trace,source_pointer=pointer))
                episodes.append(dict(id=episode_id,group_id=group,split=dec["split"],design=design["design"],
                    design_sha256=design["design_sha256"],initialization_protocols=protocols,command_source=method,
                    model_sha256=dec["policy_sha256"] if method=="frozen_clone" else None,steps=steps))
    doc=dict(schema="daedalus.shelf_episode_evidence.v1",provenance="synthetic_model_evaluation",group_id=group,
        sources={p.name:s for p,s in files},**{k:dec[k] for k in common},goals_m=goals,common_seed_rad=dec["common_seed_rad"],
        matched_nominal_q_rad=diag["initialization"]["q_rad"],initial_velocity_rad_s=diag["initialization"]["qd_rad_s"],
        invalid_matched_nominal_start_pairs=diag["initialization"]["failed_pairs"],screen_limits=dec["screen_limits"],
        eligible_frozen_designs=dec["eligible"],episodes=episodes,executions=executions,
        measured_hardware=None,training_use=None)
    return dict(doc,content_sha256=digest(doc))


def validate(document):
    if digest({k:v for k,v in document.items() if k!="content_sha256"})!=document.get("content_sha256"):
        raise ValueError("Content checksum mismatch")
    if digest(document)!=digest(export()):
        raise ValueError("Evidence differs from pinned sources")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify",type=Path)
    args=parser.parse_args()
    if args.verify:
        validate(json.loads(args.verify.read_bytes()))
        print("Verified shelf episode evidence")
    else:
        print(json.dumps(export(),sort_keys=True,indent=2,allow_nan=False))
