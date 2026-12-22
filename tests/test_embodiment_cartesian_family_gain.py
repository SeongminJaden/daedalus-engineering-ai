import copy
from fractions import Fraction
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_cartesian_family_gain as study


def report():
    return json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-family-gain-v1.json").read_bytes())


def test_split_policy_lineage_ik_and_timing_rules():
    r=report()
    assert r["decision_sha256"]==study.digest(r["decision"])
    assert r["decision"]["protocol_sha256"]==study.digest(study.protocol())
    assert r["sources"]==dict((study.PANEL_RUNS,study.single.PANEL,study.TEACHER,study.CHECKPOINT))
    old=study.base.retime.policy.segments.load(*study.PANEL_RUNS)["development"]
    panel=[x for x in r["development"] if x["family"]=="panel_zigzag"]
    assert [{k:v for k,v in x.items() if k not in ("family","retiming_status")} for x in panel]==old
    ids=set()
    for split,refs in (("development",r["development_references"]),("held_out",r["held_out_references"])):
        tasks=list(study.bc.tasks(split))
        assert len(refs)==2
        for ref,task in zip(refs,tasks,strict=True):
            assert (ref["target_base_m"],ref["task_id"],ref["task"],ref["split"])==(task["xyz_m"],task["task_id"],task["family"],split)
            assert ref["task_id"] not in ids
            ids.add(ref["task_id"])
            for name,p in ref["policies"].items():
                assert [s["goal_m"] for s in p["rows"]]==task["xyz_m"] and len(p["rows"])==4
                rows=[row for row in r[split] if row["task_id"]==ref["task_id"] and row["policy"]==name]
                for row in rows:
                    assert row["reference_sha256"]==study.digest(p)
                    timing=ref["retiming"][name]
                    if timing["status"]=="bounded":
                        assert row["segment_s"]==2*timing["minimum_common_segment_s"]
                        assert [s["time_s"] for s in row["run"]["sites"]]==[i*row["segment_s"] for i in range(4)]
                    else:
                        assert row["run"] is None


def test_family_weighted_selection_and_frozen_holdout_roster():
    r=report()
    assert len(r["development"])==48
    ids=[x["task_id"] for x in r["development_references"]]
    for s,d in r["decision"]["choices"].items():
        dev=[x for x in r["development"] if x["shape"]==s]
        assert study.choose(dev,s,study.single.PANEL_ID,ids)==d
        scores=[]
        for kp,kd in study.single.GRID:
            rows=[x for x in dev if (x["kp"],x["kd"])==(kp,kd)]
            ok=sum(Fraction(int(bool(x["run"] and x["run"]["passes_all"])),4 if x["family"]=="panel_zigzag" else 8) for x in rows)
            incomplete=sum(x["run"] is None or x["run"]["failure"] is not None for x in rows)
            worst=max((p["error_m"] for x in rows if x["run"] for p in x["run"]["sites"][1:] if p["error_m"] is not None),default=float("inf"))
            scores.append((incomplete,-ok,worst,study.single.GRID.index((kp,kd)),[kp,kd]))
        assert min(scores)[-1]==d["selected"]
        held=[x for x in r["held_out"] if x["shape"]==s]
        expected={(task,n,*g) for task in (x["task_id"] for x in r["held_out_references"])
                  for n in study.single.POLICIES for g in (study.single.GRID[0],tuple(d["selected"]))}
        assert {(x["task_id"],x["policy"],x["kp"],x["kd"]) for x in held}==expected and len(held)==len(expected)
        bad=copy.deepcopy(dev)
        bad[0]=held[0]
        with pytest.raises(ValueError,match="contaminated"):
            study.choose(bad,s,study.single.PANEL_ID,ids)
