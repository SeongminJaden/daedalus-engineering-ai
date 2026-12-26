"""Serialize development-only gauge choices and score those fixed choices on a disjoint fixture."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_triangular_paired_dataset as dataset

choice = dataset.choice
DATA_SHA = "95d39885feb3f8fa30403387433a15cfd40174cca00baec47431402a0194c5a1"
ARCHIVE = dataset.ARCHIVE.with_name("embodiment-triangular-sealed-choice-v1.json")


def checked_rows(split):
    if hashlib.sha256(dataset.ARCHIVE.read_bytes()).hexdigest()!=DATA_SHA:
        raise ValueError("Dataset hash mismatch")
    return dataset.read_design_inputs(dataset.ARCHIVE,split)


def index(rows, split):
    expected_fixture={"development":"triangular","evaluation":"raised"}[split]
    result={}
    for r in rows:
        if r["fixture"]!=expected_fixture or r["split"]!=split:
            raise ValueError("Wrong fixture or split")
        key=(r["wall_mm"],r["site"])
        if key in result or key[0] not in choice.WALLS or key[1] not in range(3):
            raise ValueError("Duplicate or unknown design/mark")
        result[key]=r
    return result


def assessment(indexed, wall, caps):
    relevant={str(site):indexed[wall,site] for site in range(3) if (wall,site) in indexed}
    designs={r["design"]["design_sha256"] for r in relevant.values()}
    mass={r["design"]["combined_mass_kg"] for r in relevant.values()}
    if len(designs)>1 or len(mass)>1:
        raise ValueError("Inconsistent assembly identity")
    if not relevant:
        return dict(status="unassessed",missing_sites=[0,1,2],assembly=None,rows=[])
    design=dict(mass_kg=mass.pop(),fixtures={"marks":{i:r["outcome"] for i,r in relevant.items()}})
    checks=choice.score(design,("marks",),caps)
    return dict(checks,assembly=designs.pop(),rows=[r["id"] for r in relevant.values()])


def select(development):
    dev=index(development,"development")
    decisions={}
    for label,caps in choice.SCENARIOS.items():
        scores={w:assessment(dev,w,caps) for w in choice.WALLS}
        passing=[w for w,r in scores.items() if r["status"]=="passed"]
        winner=min(passing,key=lambda w:(scores[w]["observed_peaks"]["mass_kg"],w),default=None)
        decisions[label]=dict(caps=dict(zip(choice.OBJECTIVES,caps)),scores=scores,wall=winner,
                             assembly=scores[winner]["assembly"] if winner else None)
    payload=dict(schema="daedalus.triangular_development_choices.v1",dataset_sha256=DATA_SHA,
                 split="development",objective="minimum mass among gauges passing all three marks; wall ID breaks ties",
                 development_rows_sha256=choice.digest(sorted(development,key=lambda r:r["id"])),
                 choices=decisions)
    return dict(payload=payload,seal_sha256=choice.digest(payload))


def evaluate(sealed,evaluation):
    payload=sealed["payload"]
    if (choice.digest(payload)!=sealed["seal_sha256"] or payload["dataset_sha256"]!=DATA_SHA or
            payload["split"]!="development"):
        raise ValueError("Invalid decision seal")
    idx=index(evaluation,"evaluation")
    results={}
    for label,decision in payload["choices"].items():
        wall=decision["wall"]
        caps=tuple(decision["caps"][k] for k in choice.OBJECTIVES)
        if wall is None:
            results[label]=dict(status="no_development_choice",score=None)
            continue
        score=assessment(idx,wall,caps)
        if score["assembly"] is not None and score["assembly"]!=decision["assembly"]:
            raise ValueError("Evaluation assembly does not match sealed choice")
        results[label]=dict(status=score["status"],score=score)
    return dict(seal_sha256=sealed["seal_sha256"],split="evaluation",scores=results)


def score_sealed(sealed):
    # A checksum alone cannot authenticate a caller-rewritten choice.
    if sealed!=select(checked_rows("development")):
        raise ValueError("Decision does not match the pinned development rows")
    return evaluate(sealed,checked_rows("evaluation"))


def audit():
    sealed=select(checked_rows("development"))
    return dict(schema="daedalus.triangular_sealed_choice_evaluation.v1",selection=sealed,
                evaluation=score_sealed(sealed))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    stage=parser.add_mutually_exclusive_group()
    stage.add_argument("--select",action="store_true")
    stage.add_argument("--evaluate",type=Path)
    args=parser.parse_args()
    if args.select:
        result=select(checked_rows("development"))
    elif args.evaluate:
        result=score_sealed(json.loads(args.evaluate.read_bytes()))
    else:
        result=audit()
    print(dataset.encoded(result),end="")
