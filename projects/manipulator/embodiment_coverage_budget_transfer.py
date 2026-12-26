"""Select a commissioned section on guide-rail marks, then score its frozen choice on separate fixtures."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from .embodiment_section_split_decision import digest, encoded

SOURCE = Path(__file__).resolve().parents[2] / "docs/physical_ai/embodiment-coverage-section-choice-v1.json"
SOURCE_SHA = "7733e372b5a4c90b7e909ec8e6f365a6cca384cf6a63c1b73332bb7f6e445e71"
DEFAULT_CAPS = dict(mass_kg=1.2, requested_nm=3.7, stress_pa=92000.)
SECTIONS = ("40x80x3.56", "50x70x3.5")
TRANSFER = ("clip_tower", "offset_bore")


def read_verified(path=SOURCE):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Changed paired evidence")
    data = json.loads(raw)
    for name, expected in data["sources"].items():
        if hashlib.sha256((path.parent / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Changed lineage source {name}")
    return data


def assess(row, mass, caps):
    measured = row["metrics"]
    observed = measured is not None
    if observed != (row["passed"] is not None) or observed != bool(row["trace_sha256"]):
        raise ValueError("Inconsistent observed label or trace")
    if observed and row["status"] != "issued":
        raise ValueError("Metrics for unissued command")
    values = dict(mass_kg=mass, requested_nm=measured["requested_nm"] if observed else None,
                  stress_pa=measured["stress_pa"] if observed else None)
    if any(v is not None and not math.isfinite(v) for v in values.values()):
        raise ValueError("Nonfinite source metric")
    margins = {k: None if v is None else caps[k]-v for k,v in values.items()}
    reasons = [k for k,v in margins.items() if v is not None and v < 0]
    if observed and row["passed"] is not True:
        reasons.append("original_physical_gates")
    if row["allowed"] is False:
        reasons.append("native_gate_withheld")
    if reasons:
        result = "ineligible"
    elif row["status"] == "abstained":
        result = "policy_abstained"
    elif not observed or row["allowed"] is not True:
        result = "unassessed"
    else:
        result = "feasible"
    return dict(index=row["index"], goal_m=row["goal_m"], request_status=row["status"], result=result,
                physical_pass=row["passed"], trace_sha256=row["trace_sha256"], margins=margins, reasons=reasons)


def group(rows, designs, caps, family, indices):
    keys = [(r["section"],r["index"]) for r in rows]
    if (any(r["family"] != family for r in rows) or len(keys) != len(set(keys)) or
            set(keys) != {(s,i) for s in SECTIONS for i in indices}):
        raise ValueError("Incomplete, duplicate or mixed-family decision inputs")
    rows_by_key = dict(zip(keys,rows,strict=True))
    if any(rows_by_key[SECTIONS[0],i]["goal_m"] != rows_by_key[SECTIONS[1],i]["goal_m"] for i in indices):
        raise ValueError("Unpaired targets")
    return {s:[assess(rows_by_key[s,i],designs[s]["identity"]["mass_kg"],caps) for i in indices] for s in SECTIONS}


def select(development_rows, designs, caps, required_marks, lineage):
    if (type(required_marks) is not int or required_marks not in (1,2) or set(caps) != set(DEFAULT_CAPS) or
            any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v <= 0 for v in caps.values())):
        raise ValueError("Expected one or two marks and finite positive caps")
    scores = group(development_rows,designs,caps,"guide_rail",range(required_marks))
    feasible = sorted((s for s in SECTIONS if all(m["result"] == "feasible" for m in scores[s])),
                      key=lambda s:(designs[s]["identity"]["mass_kg"],s))
    body = dict(source_sha256=SOURCE_SHA, lineage=lineage, split="guide_rail_only", objective="minimum mass, then section ID",
                required_marks=required_marks,caps=caps,inputs_sha256=digest(development_rows),designs=designs,
                scores=scores,feasible=feasible,selected=feasible[0] if feasible else None)
    return dict(body=body,sha256=digest(body))


def audit(caps, required_marks=2, path=SOURCE):
    data = read_verified(path)
    rows, designs = data["rows"],data["designs"]
    lineage = dict(policy_sha256=data["protocol"]["policy_sha256"], native_models=data["native_models"],
                   rates_hz=data["protocol"]["rates_hz"],payload_kg=data["protocol"]["payload_kg"],ticks=32)
    decision = select([r for r in rows if r["family"]=="guide_rail" and r["index"] < required_marks],
                      designs,caps,required_marks,lineage)
    selected = decision["body"]["selected"]
    transfers = {}
    for family in TRANSFER:
        scores = group([r for r in rows if r["family"]==family],designs,caps,family,range(2))
        marks = scores[selected] if selected else None
        transfers[family] = dict(selected=selected,marks=marks,
            complete=all(m["result"]=="feasible" for m in marks) if marks else None,
            physically_observed=sum(m["physical_pass"] is not None for m in marks) if marks else None,
            required=2, status="scored_frozen_choice" if selected else "no_development_choice")
    return dict(schema="daedalus.coverage_budget_transfer.v1",decision=decision,evaluation=transfers,
                scope="Retrospective split by fixture on previously observed synthetic tasks. Shared commissioning per section.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for k,v in DEFAULT_CAPS.items():
        parser.add_argument("--"+k.replace("_","-"),dest=k,type=float,default=v)
    parser.add_argument("--required-marks", type=int, choices=(1,2), default=2)
    args = vars(parser.parse_args())
    marks = args.pop("required_marks")
    print(encoded(audit(args, marks)),end="")
