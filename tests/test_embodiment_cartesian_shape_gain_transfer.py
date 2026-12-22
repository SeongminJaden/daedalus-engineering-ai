import copy
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_cartesian_shape_gain_transfer as study


def report():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-shape-gain-transfer-v1.json"
    return json.loads(path.read_bytes())


def test_decision_reproducible_from_development_scores_alone():
    r=report()
    assert len(r["development"])==16
    assert r["decision_sha256"]==study.wall.digest(r["decision"])
    for name,decision in r["decision"]["choices"].items():
        rows=[x for x in r["development"] if x["shape"]==name]
        assert study.choose(rows,name)==decision
        # Independent scoring of completed rows.
        def score(g):
            runs=[x["run"] for x in rows if (x["kp"],x["kd"])==g]
            return (-sum(all(s["passes"] for s in run["sites"][1:]) for run in runs),
                    max(s["error_m"] for run in runs for s in run["sites"][1:]),study.GRID.index(g))
        assert list(min(study.GRID,key=score))==decision["selected"]
        contaminated=copy.deepcopy(rows)
        contaminated[0]["split"]="held_out"
        with pytest.raises(ValueError,match="development-only"):
            study.choose(contaminated,name)
        contaminated[0]["split"]="development"
        contaminated[0]["task_id"]=r["held_out"][0]["task_id"]
        with pytest.raises(ValueError,match="development-only"):
            study.choose(contaminated,name)


def test_each_split_reference_and_exact_heldout_baseline():
    r=report()
    load=study.base.retime.policy.segments.load
    panel=load(*study.PANEL)
    shelf=load(*study.SHELF)
    assert r["sources"]==dict((study.PANEL,study.SHELF,study.base.retime.SOURCE))
    assert not {x["task_id"] for x in r["development"]}&{x["task_id"] for x in r["held_out"]}
    for x in r["development"]:
        parent,=(c for c in panel["cases"] if (c["policy"],c["record_id"])==(x["policy"],x["record_id"]))
        assert (x["segment_s"],x["reference_sha256"])==(parent["segment_s"],parent["reference_sha256"])
    for name,decision in r["decision"]["choices"].items():
        group=[x for x in r["held_out"] if x["shape"]==name]
        assert {(x["kp"],x["kd"],x["policy"]) for x in group}=={
            (*g,p) for g in (study.GRID[0],tuple(decision["selected"])) for p in study.POLICIES}
        for x in group:
            c=next(c for c in shelf["cells"] if c["shape_id"]==name and c["policy"]==x["policy"])
            base=next(run for run in c["runs"] if run["plant_hz"]==800)
            assert x["design_sha256"]==c["design_sha256"] and x["reference_sha256"]==c["reference_sha256"]
            assert x["run"]["sites"][0]==base["sites"][0]
            assert x["run"]["plant_hz"]==800 and x["segment_s"]==c["segment_s"]
            if (x["kp"],x["kd"])==study.GRID[0]:
                assert x["feedback_sha256"]==base["feedback_sha256"]
