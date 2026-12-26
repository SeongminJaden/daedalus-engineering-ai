"""Export linked, split-scoped design/mark observations for two commissioned triangular fixtures."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_triangular_fixture_decision as choice

DECISION_SHA = "9359ac3f4e5c5f5f3da8604aab426bf0a41a0baea5963d0744827b796435244a"
ARCHIVE = choice.ARCHIVE.with_name("embodiment-triangular-paired-dataset-v1.json")
SPLITS = {"triangular":"development", "raised":"evaluation"}
SCHEMA = "daedalus.embodiment.triangular_paired_dataset.v1"


def encoded(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"


def pack_outcome(record, run):
    executed = record["status"] in ("passed","failed")
    if ((run is not None)!=executed or
            (record["metrics"] is not None)!=executed or (record["gates"] is not None)!=executed):
        raise ValueError("Missing or fabricated simulation evidence")
    if run is None:
        if record["trace_sha256"] is not None:
            raise ValueError("Unexecuted mark has a trace")
        if record["status"] not in ("blocked","excluded","abstained","ik_failed","unassessed"):
            raise ValueError("Unknown missing outcome")
        return dict(record,final_state_sha256=None,stock_sha256=None,stop=None)
    if choice.digest(run["trace"])!=record["trace_sha256"] or run["trace_sha256"]!=record["trace_sha256"]:
        raise ValueError("Execution digest mismatch")
    state={k:run["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    return dict(record,final_state_sha256=choice.digest(state),stock_sha256=run["stock_sha256"],stop=run["stop"])


def export():
    raw=choice.ARCHIVE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DECISION_SHA:
        raise ValueError("Decision archive hash mismatch")
    decision=json.loads(raw)
    if decision["source_sha256"]!=choice.PINS:
        raise ValueError("Decision and source pins differ")
    thin=choice.load("triangular-plate-validation")
    thick=choice.load("triangular-commissioned-gauge")
    raised=choice.load("raised-triangle-transfer")
    designs={}
    rows=[]
    for w,d in decision["designs"].items():
        thin_arm=w=="3.5"
        commission=(thin["cases"]["0"]["identity"]["commissioning_traces"] if thin_arm
                    else thick["commissioning_trace_sha256"])
        approach=(thin["approach_trace_sha256"] if thin_arm else thick["approach"][-1]["run"]["trace_sha256"])
        designs[w]=dict(design_sha256=d["design_sha256"],combined_mass_kg=d["mass_kg"],start_sha256=d["start_sha256"],
                        commissioning_trace_sha256=commission,approach_final_trace_sha256=approach)
        for fixture,marks in d["fixtures"].items():
            for site,record in sorted(marks.items()):
                if fixture=="triangular" and thin_arm:
                    src="triangular-plate-validation"
                    path="/cases/"+site
                    c=thin["cases"][site]
                    mode=c["modes"]["adapted"]
                    policy=mode["decision"]
                    request=c["request"]
                    e=c["executions"].get(mode["execution_key"],{})
                    run=e.get("extended")
                    run_path=path+"/executions/"+mode["execution_key"]+"/extended" if run else None
                    state=c["start"]
                else:
                    if fixture=="raised":
                        src="raised-triangle-transfer"
                        path=f"/cases/{w}/marks/{site}"
                        c=raised["cases"][w]["marks"][int(site)]
                    else:
                        src="triangular-commissioned-gauge"
                        path=f"/cases/{site}/revised"
                        c=thick["cases"][site]["revised"]
                    request,policy,run,state=c.get("request"),c["policy"],c["run"],c["start"]
                    run_path=path+"/run" if run else None
                if state is not None and choice.digest(state)!=d["start_sha256"]:
                    raise ValueError("Mismatched achieved release")
                if request and request["goal_xyz"]!=record["goal_m"]:
                    raise ValueError("Request target mismatch")
                task_id=decision["task_seals"][choice.FIXTURES.index(fixture)]
                pair_id=choice.digest([SCHEMA,task_id,site,record["goal_m"]])
                rows.append(dict(id=choice.digest([pair_id,d["design_sha256"],d["start_sha256"]]),pair_id=pair_id,
                    fixture=fixture,split=SPLITS[fixture],site=int(site),wall_mm=w,task_id=task_id,
                    start_sha256=d["start_sha256"] if state is not None else None,request=request,policy_decision=policy,
                    source=src,source_pointer=path,run_pointer=run_path,outcome=pack_outcome(record,run)))
    return dict(schema=SCHEMA,decision_sha256=DECISION_SHA,sources=choice.PINS,training_permitted=False,
                provenance="synthetic closed-loop evaluation",decision_scope="retrospective budgets",
                policy_sha256=decision["policy_sha256"],limits=decision["original_limits"],
                protocol=dict(payload_kg=.125,ticks=24,controller_hz=32,plant_hz=256),designs=designs,
                fixture_splits=SPLITS,rows=rows,decision_pointers={s:"/scenarios/"+s for s in decision["scenarios"]})


def validate(data):
    if data.get("training_permitted") is not False or data.get("fixture_splits")!=SPLITS:
        raise ValueError("Invalid split or training permission")
    if any(r["split"]!=SPLITS.get(r["fixture"]) for r in data["rows"]):
        raise ValueError("Fixture split leakage")
    if encoded(data)!=encoded(export()):
        raise ValueError("Dataset differs from the pinned source records")
    return dict(rows=len(data["rows"]),pairs=len({r["pair_id"] for r in data["rows"]}),
                executions=sum(r["run_pointer"] is not None for r in data["rows"]))


def read_design_inputs(path, split):
    if split not in SPLITS.values():
        raise ValueError("Expected development or evaluation")
    data=json.loads(Path(path).read_bytes())
    validate(data)
    return [dict(row,design=data["designs"][row["wall_mm"]],policy_sha256=data["policy_sha256"],
                 limits=data["limits"],protocol=data["protocol"]) for row in data["rows"] if row["split"]==split]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read",type=Path)
    parser.add_argument("--split",choices=tuple(SPLITS.values()))
    args=parser.parse_args()
    if bool(args.read)!=bool(args.split):
        parser.error("--read and --split must be supplied together")
    print(encoded(read_design_inputs(args.read,args.split) if args.read else export()),end="")
