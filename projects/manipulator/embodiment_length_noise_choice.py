"""Compare calibration choices using only the immutable packaged eight-row evaluation dataset."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from . import embodiment_length_noise_dataset as dataset

FILE = Path(__file__).resolve().parents[2]/"docs/physical_ai/embodiment-length-noise-evaluation-v1.json"
SHA = "8237b7ca89837f5a4b748d73e786ae6a4015377b9006e5665ba5067b3b48ab1f"
LIMITS = dict(terminal_error_m=.001,peak_stress_pa=100000.,peak_tip_displacement_m=.5e-6)
METHODS = ("nominal_control","clean_control","signed_noise")


def aggregate(statuses):
    return "fail" if "fail" in statuses else "pass" if statuses and all(s=="pass" for s in statuses) else "unassessed"


def score(values):
    results=[]
    for key,cap in LIMITS.items():
        x=values.get(key)
        if x is None:
            results.append("unassessed")
        elif type(x) not in (float,int) or not math.isfinite(x) or x<0:
            raise ValueError("Malformed numeric evidence")
        else:
            results.append("pass" if x<=cap else "fail")
    return aggregate(results)


def decide(doc):
    if (doc["scope"]!=dataset.SCOPE or doc["schema"]!=dataset.SCHEMA or doc["sources"]!=dataset.SOURCES
        or dataset.digest(doc["task"])!=doc["task_sha256"] or doc["task"]["split"]!=doc["scope"]["task_split"]):
        raise ValueError("Invalid task, split or evidence lineage")
    limits=doc["clocks_and_limits"]
    if (limits["goal_limit_m"],limits["stress_limit_pa"],limits["tip_displacement_limit_m"])!=tuple(LIMITS.values()):
        raise ValueError("Control verdicts apply only to the registered limits")
    by_key={}
    identity={}
    policy=set()
    for i,r in enumerate(doc["rows"]):
        key=(r["actual_offset_m"],r["goal_index"],r["noise_sign"])
        offset,j,sign=key
        if offset not in (-.0005,.0005) or j not in (0,1) or sign not in (-1,1) or key in by_key:
            raise ValueError("Unexpected or duplicate scenario")
        if (r["split_group_sha256"]!=doc["task_sha256"] or r["goal_m"]!=doc["task"]["goals_m"][j] or
            r["goal_id"]!=dataset.digest([doc["task_sha256"],j,r["goal_m"]])):
            raise ValueError("Mismatched goal or split")
        design=r["actual_plant_sha256"]
        if identity.setdefault(offset,design)!=design:
            raise ValueError("Mismatched actual plant")
        policy.add(r["frozen_policy_sha256"])
        by_key[key]=(i,r)
    if len(policy)>1:
        raise ValueError("Different policies across comparisons")
    choices=[]
    for method in METHODS:
        records=[]
        for offset in (-.0005,.0005):
            for j in (0,1):
                signs=[by_key.get((offset,j,s)) for s in (-1,1)]
                present=[x for x in signs if x is not None]
                if len(present)==2 and present[0][1]["request_sha256"]!=present[1][1]["request_sha256"]:
                    raise ValueError("Different policy requests across signs")
                if method!="signed_noise" and len(present)==2 and present[0][1][method]!=present[1][1][method]:
                    raise ValueError("Conflicting duplicate control")
                groups=[[x] if x else [] for x in signs] if method=="signed_noise" else [present]
                for k,group in enumerate(groups):
                    samples=[f"/rows/{i}" for i,_ in group]
                    metrics=dict.fromkeys(LIMITS)
                    archived="unassessed"
                    run_sha=None
                    if group:
                        r=group[0][1]
                        rec=r["outcome"] if method=="signed_noise" else r[method]
                        run_sha=rec["run_sha256"]
                        data=(rec["summary"] or {}) if method=="signed_noise" else rec
                        metrics={key:data.get(key) for key in LIMITS}
                        if run_sha and rec["status"] in ("pass","fail"):
                            archived=rec["status"]
                    numeric=score(metrics)
                    if archived=="pass" and numeric=="fail":
                        raise ValueError("Archived pass contradicts numeric evidence")
                    if archived=="unassessed":
                        numeric="unassessed"
                    records.append(dict(actual_offset_m=offset,goal_index=j,sign=(-1,1)[k] if method=="signed_noise" else None,
                                        dataset_rows=samples,run_sha256=run_sha,metrics=metrics,
                                        archived_status=archived,numeric_status=numeric))
        choices.append(dict(method=method,required_count=len(records),
                            observed_count=sum(r["run_sha256"] is not None for r in records),
                            registered_status=aggregate([r["archived_status"] for r in records]),
                            numeric_status=aggregate([r["numeric_status"] for r in records]),
                            records=records))
    return dict(schema="daedalus.length_noise_choice.v1",dataset_sha256=SHA,task_sha256=doc["task_sha256"],
                split=doc["task"]["split"],frozen_policy_sha256=sorted(policy),actual_plant_sha256=identity,
                limits=LIMITS,protocol=doc["clocks_and_limits"],duration_s=doc["duration_s"],choices=choices,
                registered_feasible=[m["method"] for m in choices if m["registered_status"]=="pass"],
                numeric_feasible=[m["method"] for m in choices if m["numeric_status"]=="pass"])


def study(path=FILE):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("Packaged dataset hash mismatch")
    return decide(json.loads(raw))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset",nargs="?",default=FILE)
    print(json.dumps(study(parser.parse_args().dataset),sort_keys=True,indent=2,allow_nan=False))
