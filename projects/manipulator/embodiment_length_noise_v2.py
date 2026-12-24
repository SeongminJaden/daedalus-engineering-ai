"""Supplement the pinned v1 dataset with verified numeric clean and nominal control responses."""
import argparse
import hashlib
import json
from pathlib import Path
from . import embodiment_length_noise_choice as v1

digest=v1.dataset.digest
CLEAN=v1.dataset.SOURCES["clean"]
NOMINAL="976a58cc66d2d9dba399fb4fc59c6ff936d82a99fe8c1b9a865ec0801d1af58d"
FILE=v1.FILE.with_name("embodiment-length-noise-controls-v2.json")
SUPPLEMENT_SHA="1f8c7b267fe6599550cf9c7c01d60b88b88417c77737be0f3742763060c8e0cf"


def read(path,sha):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("File digest mismatch")
    return json.loads(raw)


def peaks(run,control):
    if (digest(run) if run is not None else None)!=control["run_sha256"]:
        raise ValueError("Control run digest mismatch")
    if run is None:
        return dict.fromkeys((*v1.LIMITS,"peak_applied_nm"))
    r,b=run["rigid"],run["beam"]
    if r["terminal_task_error_m"]!=control["terminal_error_m"] or b["status"]!=control["status"]:
        raise ValueError("Control outcome mismatch")
    result=dict(terminal_error_m=r["terminal_task_error_m"],peak_applied_nm=max(
        (abs(x) for s in r["trace"] if s["command"] for x in s["command"]["applied_nm"]),default=None))
    for field,key in (("peak_stress_pa","stress_pa"),("peak_tip_displacement_m","displacement_m")):
        val=max((s[key] for s in b["samples"]),default=None)
        if val!=(b["peaks"][key][key] if b["peaks"][key] else None):
            raise ValueError("Peak witness differs from saved samples")
        result[field]=val
    return result


def supplement(doc,clean,nominal):
    v1.decide(doc)  # validates task identity, policy, paired requests, and repeated signed controls
    if (clean["frozen_policy_sha256"]!=nominal["frozen_policy_sha256"] or
            any(clean["protocol"][k]!=v or nominal["protocol"][k]!=v for k,v in doc["clocks_and_limits"].items()) or clean["protocol"]["seed_q_rad"]!=doc["task"]["seed_q_rad"]):
        raise ValueError("Incompatible control protocol")
    clean_rows={(r["actual_offset_m"],c["index"]):(r,c,f"/rows/{i}/cases/{j}/run")
                for i,r in enumerate(clean["rows"]) for j,c in enumerate(r["cases"])}
    nominal_rows={(r["offset_m"],r["index"]):(r,f"/rows/{i}/result") for i,r in enumerate(nominal["rows"])}
    result=[]
    for r in doc["rows"]:
        if r["noise_sign"]!=1:
            continue
        key=(r["actual_offset_m"],r["goal_index"])
        cr,cc,cp=clean_rows[key]
        nc,np=nominal_rows[key]
        if (cr["actual_design_sha256"]!=r["actual_plant_sha256"] or nc["actual_design_sha256"]!=r["actual_plant_sha256"]
            or cc["request_sha256"]!=r["request_sha256"] or nc["request"]["request_sha256"]!=r["request_sha256"]
            or cc["goal_m"]!=r["goal_m"] or nc["goal_m"]!=r["goal_m"] or cc["gate"]!=r["gate"] or nc["gate"]!=r["gate"]
            or r["frozen_policy_sha256"]!=clean["frozen_policy_sha256"]):
            raise ValueError("Unpaired control identity")
        for method,run,ptr,source in (("clean_control",cc["run"],cp,CLEAN),("nominal_control",nc["result"],np,NOMINAL)):
            if run and run["rigid"]["trace"][0]["q_rad"]!=doc["task"]["seed_q_rad"]:
                raise ValueError("Saved initial state disagrees with task")
            control=r[method]
            if method=="nominal_control" and cc["nominal_control"]["run_sha256"]!=control["run_sha256"]:
                raise ValueError("Noiseless report points to a different nominal control")
            result.append(dict(method=method,actual_offset_m=key[0],goal_index=key[1],
                goal_id=r["goal_id"],actual_plant_sha256=r["actual_plant_sha256"],request_sha256=r["request_sha256"],
                run_sha256=control["run_sha256"],source_sha256=source,source_pointer=ptr,status=control["status"],
                metrics=peaks(run,control)))
    return dict(schema="daedalus.length_noise_controls.v2",v1_sha256=v1.SHA,
                source_files=dict(clean=CLEAN,nominal=NOMINAL),task_sha256=doc["task_sha256"],
                split=doc["task"]["split"],policy_sha256=clean["frozen_policy_sha256"],controls=result)


def decision(doc,extra):
    if (extra["v1_sha256"]!=v1.SHA or extra["task_sha256"]!=doc["task_sha256"]
        or extra["source_files"]!={"clean":CLEAN,"nominal":NOMINAL} or extra["split"]!=doc["task"]["split"]):
        raise ValueError("Different supplement lineage")
    controls={(c["method"],c["actual_offset_m"],c["goal_index"]):c for c in extra["controls"]}
    if len(controls)!=len(extra["controls"]):
        raise ValueError("Duplicate enriched control")
    originals=v1.decide(doc)["choices"]
    choices=[]
    cap=doc["clocks_and_limits"]["cap_nm"]
    for option in originals:
        method=option["method"]
        rows=[]
        for rec in option["records"]:
            data=doc["rows"][int(rec["dataset_rows"][0].split("/")[-1])] if rec["dataset_rows"] else None
            met=dict.fromkeys((*v1.LIMITS,"peak_applied_nm"))
            link=None
            if data and method=="signed_noise" and data["outcome"]["summary"]:
                met.update({k:data["outcome"]["summary"].get(k) for k in met})
            elif data and method!="signed_noise":
                c=controls.get((method,rec["actual_offset_m"],rec["goal_index"]))
                if c:
                    if any(c[k]!=data[k] for k in ("goal_id","request_sha256","actual_plant_sha256")) or (
                        c["run_sha256"]!=rec["run_sha256"] or c["status"]!=rec["archived_status"]
                        or extra["policy_sha256"]!=data["frozen_policy_sha256"]):
                        raise ValueError("Supplement-to-dataset control mismatch")
                    met.update(c["metrics"])
                    link=c["source_pointer"]
            torque=met["peak_applied_nm"]
            torque_status="unassessed" if torque is None else "pass" if 0<=torque<=cap else "fail"
            numeric=v1.aggregate([v1.score(met),torque_status])
            archived=rec["archived_status"]
            if (archived,numeric) in (("pass","fail"),("fail","pass")):
                raise ValueError("Archived verdict contradicts numeric evidence")
            status=numeric if archived!="unassessed" else "unassessed"
            rows.append(dict(offset_m=rec["actual_offset_m"],goal_index=rec["goal_index"],sign=rec["sign"],
                             metrics=met,status=status,dataset_rows=rec["dataset_rows"],source_pointer=link,
                             run_sha256=rec["run_sha256"]))
        choices.append(dict(method=method,status=v1.aggregate([r["status"] for r in rows]),records=rows))
    return dict(schema="daedalus.length_noise_numeric_choice.v2",dataset_sha256=v1.SHA,supplement_content_sha256=digest(extra),
                limits=dict(v1.LIMITS,peak_applied_nm=cap),choices=choices,
                feasible=[c["method"] for c in choices if c["status"]=="pass"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild",nargs=2,metavar=("CLEAN_REPORT","NOMINAL_REPORT"))
    args=parser.parse_args()
    doc=read(v1.FILE,v1.SHA)
    out=(supplement(doc,read(args.rebuild[0],CLEAN),read(args.rebuild[1],NOMINAL)) if args.rebuild
         else decision(doc,read(FILE,SUPPLEMENT_SHA)))
    print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
