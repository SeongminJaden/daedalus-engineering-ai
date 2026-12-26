"""Package paired route-selection and transfer evidence without multiplying executions by budget."""
import argparse
import json
from pathlib import Path

from . import embodiment_raised_payload_choice_transfer as transfer

route = transfer.route
digest = route.fixture.digest
encoded = transfer.dataset.encoded
ARCHIVE = route.ARCHIVE.with_name("embodiment-payload-decision-dataset-v1.json")
TRANSFER_SHA = "4cb44e834996c064fcae568d98211e4abb6023bfee51fec71ea6859746b0db50"
SPLITS = ("design_selection","transfer_evaluation")
SCHEMA = "daedalus.embodiment.payload_decision_dataset.v1"


def export():
    src=transfer.pinned(route.ARCHIVE,transfer.SOURCE_SHA)
    tgt=transfer.pinned(transfer.ARCHIVE,TRANSFER_SHA)
    original=transfer.pinned(transfer.dataset.ARCHIVE,transfer.TARGET_SHA)
    if transfer.freeze(src)!=tgt["selection"] or tgt["target_sha256"]!=transfer.TARGET_SHA:
        raise ValueError("Invalid frozen decision lineage")
    target_rows={r["id"]:r for r in original["rows"] if r["fixture"]=="triangular"}
    target_fixtures={r["task_id"] for r in target_rows.values()}
    if len(target_fixtures)!=1 or src["fixture_sha256"] in target_fixtures:
        raise ValueError("Fixture groups must be disjoint")
    protocols={
        SPLITS[0]:dict(fixture="raised",task_id=src["fixture_sha256"],ticks=16,order=[0,2,1],handoff="ordered"),
        SPLITS[1]:dict(fixture="triangular",task_id=target_fixtures.pop(),ticks=24,order=[0,1,2],handoff="independent")}
    equipment={}
    groups={}
    marks={}
    ids={}
    traces=set()
    for wall,design in src["designs"].items():
        equipment[wall]={k:design[k] for k in ("design_sha256","mass_kg","start_sha256")}
        for split,archive in zip(SPLITS,(src,tgt)):
            protocol=protocols[split]
            for load in ("125","150"):
                key=digest([SCHEMA,protocol["task_id"],design["design_sha256"],int(load)])
                ids[split,wall,load]=key
                rows=archive["designs"][wall]["loads"].get(load,[])
                mark_ids=[]
                for i,mark in enumerate(rows):
                    if mark["site"]!=protocol["order"][i]:
                        raise ValueError("Site order mismatch")
                    if split==SPLITS[1]:
                        source=target_rows[mark["row_id"]]
                        if source["outcome"]["trace_sha256"]!=mark["trace_sha256"] or source["wall_mm"]!=wall:
                            raise ValueError("Target mark identity mismatch")
                    mid=digest([key,mark["site"]])
                    trace=mark["trace_sha256"]
                    if trace and trace in traces:
                        raise ValueError("Duplicate execution")
                    if trace:
                        traces.add(trace)
                    marks[mid]=dict(mark,group_id=key,archive_pointer=f"/designs/{wall}/loads/{load}/{i}")
                    mark_ids.append(mid)
                groups[key]=dict(split=split,wall_mm=wall,payload_g=int(load),task_id=protocol["task_id"],
                                 release_sha256=design["start_sha256"][load] if rows else None,
                                 required_marks=3,mark_ids=mark_ids,coverage="complete" if len(rows)==3 else "missing")
    contexts={}
    for name,row in src["contexts"].items():
        frozen=tgt["contexts"][name]
        if frozen["frozen_wall"]!=row["robust"]["selected"]:
            raise ValueError("Changed transferred choice")
        comparisons={}
        for split,archive in zip(SPLITS,(src,tgt)):
            by_wall={}
            for wall,d in archive["designs"].items():
                scores={ids[split,wall,l]:route.assess(d,[l],row["caps"]) for l in ("125","150")}
                combined=route.assess(d,["125","150"],row["caps"])
                expected=(row["robust"]["scores"][wall] if split==SPLITS[0] else
                          frozen["fixed_gauges"][wall]["required_two_loads"])
                if combined!=expected:
                    raise ValueError("Combined assessment mismatch")
                by_wall[wall]=dict(per_group=scores,required_two_loads=combined)
            comparisons[split]=by_wall
        contexts[name]=dict(caps=row["caps"],frozen_wall=frozen["frozen_wall"],nominal_wall=row["nominal"]["selected"],
                            transfer_observed_status=frozen["policy_status"],assessments=comparisons)
    return dict(schema=SCHEMA,sources={route.ARCHIVE.name:transfer.SOURCE_SHA,transfer.ARCHIVE.name:TRANSFER_SHA,
                transfer.dataset.ARCHIVE.name:transfer.TARGET_SHA},policy_sha256=src["model_sha256"],
                selection_seal_sha256=tgt["selection"]["seal_sha256"],training_permitted=False,
                usage="retrospective design selection and archived transfer evaluation",
                controller_hz=32,plant_hz=256,original_limits=src["original_limits"],protocols=protocols,
                designs=equipment,groups=groups,marks=marks,contexts=contexts)


def validate(data):
    if data.get("training_permitted") is not False:
        raise ValueError("Training permission mismatch")
    for g in data["groups"].values():
        if g["split"] not in SPLITS or g["task_id"]!=data["protocols"][g["split"]]["task_id"]:
            raise ValueError("Fixture split leakage")
    if encoded(data)!=encoded(export()):
        raise ValueError("Dataset differs from pinned evidence")
    return dict(contexts=len(data["contexts"]),groups=len(data["groups"]),marks=len(data["marks"]),
                executed=sum(bool(m["trace_sha256"]) for m in data["marks"].values()))


def read(path,split):
    if split not in SPLITS:
        raise ValueError("Expected design_selection or transfer_evaluation")
    data=json.loads(Path(path).read_bytes())
    validate(data)
    groups={k:g for k,g in data["groups"].items() if g["split"]==split}
    # Split-scoped context views must omit the other split's scores and transfer verdicts.
    contexts={k:dict(caps=c["caps"],frozen_wall=c["frozen_wall"],assessments=c["assessments"][split])
              for k,c in data["contexts"].items()}
    return dict(protocol=data["protocols"][split],designs=data["designs"],contexts=contexts,groups=groups,
                marks={k:m for k,m in data["marks"].items() if m["group_id"] in groups})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read",type=Path)
    parser.add_argument("--split",choices=SPLITS)
    args=parser.parse_args()
    if bool(args.read)!=bool(args.split):
        parser.error("--read and --split must be supplied together")
    print(encoded(read(args.read,args.split) if args.read else export()),end="")
