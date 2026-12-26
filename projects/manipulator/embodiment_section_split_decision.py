"""Seal spacer-only wall choices and evaluate them on each registered transfer role."""
import hashlib
import json
import math

from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[2]/"docs"/"physical_ai"/"embodiment-section-transfer-dataset-v1.json"
ROLES = {"spacer":"design_selection","manifold":"retrospective_transfer","shim_carrier":"prospective_transfer"}


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"


def digest(value):
    return hashlib.sha256(encoded(value).rstrip("\n").encode()).hexdigest()


DATA_SHA = "a6b30cb2ba48aee9221fee57a5726a1902aae30e62ec3ca6759f70b5579d8f73"
ARCHIVE = DATA_PATH.with_name("embodiment-section-split-decision-v1.json")
BASE = dict(stress_pa=95000.,requested_nm=4.,mass_kg=1.33,elapsed_s=3.5)
CONTEXTS = {"registered": BASE, "light_mass": dict(BASE,mass_kg=1.315),
            "torque_reserve": dict(BASE,requested_nm=3.90)}
WALLS = ("4.0","4.1")


def inputs(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA:
        raise ValueError("Section dataset digest mismatch")
    return json.loads(raw)


def assess(row,design,caps):
    outcome=row["outcome"]
    values=dict(mass_kg=design["forearm_plus_drive_mass_kg"],stress_pa=None,requested_nm=None,elapsed_s=None)
    failures=[]
    if outcome is not None:
        values.update(outcome["observed_peaks"],elapsed_s=outcome["elapsed_s"].get("200"))
    for mark in row["marks"] or []:
        if mark["gates"] and not all(mark["gates"].values()):
            failures.append(f"mark_{mark['index']+1}/physical_gate")
        if mark["status"]=="failed":
            failures.append(f"mark_{mark['index']+1}/failed")
    for name,phase in design["commissioning"].items():
        if phase["status"]!="passed":
            failures.append(name+"/commissioning")
    margins={k:float(caps[k]-v) if v is not None and math.isfinite(v) else None for k,v in values.items()}
    failures.extend(k for k,v in margins.items() if v is not None and v<0)
    missing=[k for k,v in margins.items() if v is None]
    if (row["marks"] is None or len(row["marks"])!=row["required_marks"]
            or any(m["metrics"] is None for m in row["marks"])):
        missing.append("full_mark_coverage")
    status="ineligible" if failures else "unknown" if missing else "feasible"
    return dict(episode_id=row["episode_id"],status=status,values=values,margins=margins,
                failures=failures,missing=missing,source_status=row["status"],
                witnesses=outcome["witnesses"] if outcome else None)


def group(rows,designs,caps,fixture):
    role=ROLES[fixture]
    if (len(rows)!=2 or {r["wall_mm"] for r in rows}!=set(WALLS)
            or any(r["role"]!=role or r["fixture"]!=fixture for r in rows)
            or len({r["task_id"] for r in rows})!=1):
        raise ValueError("Incomplete or mixed fixture roles")
    return {r["wall_mm"]:assess(r,designs[r["wall_mm"]],caps) for r in rows}


def best(scores):
    walls=[wall for wall,row in scores.items() if row["status"]=="feasible"]
    return min(walls,key=lambda w:(scores[w]["values"]["stress_pa"],scores[w]["values"]["mass_kg"],w),default=None)


def freeze(rows,designs,caps):
    scores=group(rows,designs,caps,"spacer")
    body=dict(caps=caps, role="design_selection",objective=["min_peak_stress_pa","min_mass_kg","wall_id"],
              scores=scores,chosen_wall=best(scores),task_id=rows[0]["task_id"],
              development_episode_sha256=digest(sorted(rows,key=lambda r:r["wall_mm"])))
    return dict(body=body,sha256=digest(body))


def evaluate(receipt,rows,designs,fixture):
    if digest(receipt["body"])!=receipt["sha256"] or fixture=="spacer":
        raise ValueError("Invalid decision receipt or evaluation fixture")
    body=receipt["body"]
    scores=group(rows,designs,body["caps"],fixture)
    chosen=body["chosen_wall"]
    observed_best=best(scores)
    complete=all(not s["missing"] for s in scores.values())
    regret=None
    if chosen and scores[chosen]["status"]=="feasible" and observed_best and complete:
        regret=scores[chosen]["values"]["stress_pa"]-scores[observed_best]["values"]["stress_pa"]
    return dict(role=ROLES[fixture],sealed_receipt_sha256=receipt["sha256"],chosen_wall=chosen,
                chosen_status=scores[chosen]["status"] if chosen else "abstained",
                scores=scores,best_observed_wall=observed_best,full_comparison_observed=complete,
                stress_regret_pa=regret)


def audit():
    data=inputs(DATA_PATH)
    dev=[r for r in data["episodes"] if r["role"]=="design_selection"]
    designs=data["designs"]
    decisions={name:freeze(dev,designs,caps) for name,caps in CONTEXTS.items()}
    if decisions["registered"]["body"]["chosen_wall"]!=data["frozen_choice"]:
        raise ValueError("Registered choice parity failed")
    evaluations={}
    for fixture in ("manifold","shim_carrier"):
        rows=[r for r in data["episodes"] if r["fixture"]==fixture]
        evaluations[fixture]={k:evaluate(v,rows,designs,fixture) for k,v in decisions.items()}
    return dict(schema="daedalus.embodiment.section_split_decision.v1",dataset_sha256=DATA_SHA,
                policy_sha256=data["policy_sha256"],source_decision_sha256=data["development_receipt_sha256"],
                decisions=decisions,evaluations=evaluations)


if __name__=="__main__":
    print(encoded(audit()),end="")
