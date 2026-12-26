"""Compute minimum-mass gauge decisions from authenticated ordered-route marks."""
import argparse
import hashlib
from pathlib import Path

from . import embodiment_payload_decision_dataset as dataset

DATA_SHA = "7ee3e4314f904cf1d9ac4c9f8525f1262749783db8a257ed5b60b2475146026f"
ARCHIVE = dataset.ARCHIVE.with_name("embodiment-payload-decision-receipt-v1.json")
LOADS = (125, 150)
SITES = (0, 2, 1)
GATES = {"completed", "unclipped", "tracking", "stock", "stress_pa", "displacement_m"}


def scores(view, caps):
    protocol=view["protocol"]
    if protocol["fixture"]!="raised" or protocol["order"]!=list(SITES) or protocol["ticks"]!=16:
        raise ValueError("Expected design_selection route protocol")
    for group in view["groups"].values():
        if group["split"]!="design_selection" or group["task_id"]!=protocol["task_id"]:
            raise ValueError("Foreign fixture or split")
    if any(mark["group_id"] not in view["groups"] for mark in view["marks"].values()):
        raise ValueError("Orphan mark or foreign split")
    result={}
    for wall,design in view["designs"].items():
        limited={"mass_kg": design["mass_kg"]}
        witnesses={"mass_kg":design["design_sha256"]}
        failures=[]
        missing=[]
        observed=0
        for load in LOADS:
            gid=dataset.digest([dataset.SCHEMA,protocol["task_id"],design["design_sha256"],load])
            group=view["groups"].get(gid)
            for site in SITES:
                mid=dataset.digest([gid,site])
                mark=view["marks"].get(mid)
                if group is None or mid not in group["mark_ids"] or mark is None:
                    missing.append(dict(payload_g=load,site=site))
                    continue
                if mark["group_id"]!=gid or mark["site"]!=site:
                    raise ValueError("Mismatched evidence group")
                if mark["status"]=="unassessed":
                    missing.append(dict(payload_g=load,site=site))
                elif mark["status"]!="passed":
                    failures.append(dict(mark_id=mid,status=mark["status"]))
                elif set(mark["gates"] or {})!=GATES or not all(v is True for v in mark["gates"].values()):
                    raise ValueError("Passing mark lacks verified gates")
                if mark["metrics"] is None:
                    if mark["status"]!="unassessed":
                        missing.append(dict(payload_g=load,site=site))
                    continue
                observed+=1
                for metric in ("stress_pa","requested_nm","tracking_m"):
                    value=mark["metrics"].get(metric)
                    if value is None:
                        missing.append(dict(mark_id=mid,metric=metric))
                    elif metric not in limited or value>limited[metric]:
                        limited[metric]=value
                        witnesses[metric]=mid
        margins={k:cap-limited[k] if k in limited else None for k,cap in caps.items()}
        exceeded=[k for k,m in margins.items() if m is not None and m<0]
        status="failed" if failures or exceeded else "unassessed" if missing else "passed"
        result[wall]=dict(status=status,observed_marks=observed,required_marks=6,peaks=limited,
                          witness_ids=witnesses,margins=margins,exceeded=exceeded,failures=failures,missing=missing)
    return result


def receipt(path=dataset.ARCHIVE, names=None):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=DATA_SHA:
        raise ValueError("Input dataset hash mismatch")
    view=dataset.read(path,"design_selection")
    contexts=view["contexts"]
    requested=sorted(contexts) if names is None else sorted(set(names))
    if not requested or set(requested)-contexts.keys():
        raise ValueError("Expected registered context names")
    entries={}
    for name in requested:
        ctx=contexts[name]
        gauges=scores(view,ctx["caps"])
        feasible=[w for w,v in gauges.items() if v["status"]=="passed"]
        selected=min(feasible,key=lambda w:(view["designs"][w]["mass_kg"],w),default=None)
        if selected!=ctx["frozen_wall"]:
            raise ValueError("Recomputed choice differs from frozen choice")
        for w,v in gauges.items():
            if v["margins"]!=ctx["assessments"][w]["required_two_loads"]["margins"]:
                raise ValueError("Recomputed margins differ from archived assessment")
        entries[name]=dict(caps=ctx["caps"],gauges=gauges,feasible=feasible,selected=selected,
                           decision="selected" if feasible else "abstained")
    result=dict(schema="daedalus.embodiment.payload_decision_receipt.v1",source_sha256=DATA_SHA,
                split="design_selection",training_permitted=False,task= view["protocol"],
                marks_sha256=dataset.digest(view["marks"]),unique_marks=len(view["marks"]),loads_g=LOADS,
                rule="minimum combined mass among gauges passing all six marks; then wall ID",entries=entries)
    return dict(receipt=result,receipt_sha256=dataset.digest(result))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset",type=Path,default=dataset.ARCHIVE)
    parser.add_argument("--context",action="append",help="Registered context name; repeat to select several")
    args=parser.parse_args()
    print(dataset.encoded(receipt(args.dataset,args.context)),end="")
