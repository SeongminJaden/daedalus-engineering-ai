import copy
import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_cartesian_shelf_corner_replay as study


def report():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-shelf-corner-replay-v1.json").read_bytes())


def test_frozen_source_selection_four_unique_designs_and_replayed_peaks():
    r=report()
    src=study.wall.base.retime.policy.segments.load(*study.SOURCE)
    selected,pairs=study.selections(src)
    assert selected==r["selected"] and r["sources"][study.SOURCE[0]]==study.SOURCE[1]
    assert pairs["reversal"]==((.2,)*3,(-.2,)*3)
    assert len(r["runs"])==8 and len({x["design_sha256"] for x in r["runs"]})==4
    for x in r["runs"]:
        g=src["groups"][x["nominal_shape"]]
        c=next(c for c in g["corners"] if c["offset_mm"]==x["offset_mm"])
        i,orig=next((i,s) for i,s in enumerate(g["sources"]) if s["policy"]==x["policy"] and s["plant_hz"]==800)
        assert x["frozen_800hz"]==c["responses"][i]
        assert x["design_sha256"]==c["section"]["design_sha256"] and x["mass_kg"]==c["section"]["mass_kg"]
        assert x["nominal_feedback_sha256"]==orig["feedback_sha256"] and x["reference_sha256"]==orig["reference_sha256"]
        assert [s["time_s"] for s in x["sites"]]==[i*x["segment_s"] for i in range(3)]
        assert x["max_deadline_discrepancy_m"]<=1e-12 and x["max_elbow_residual_nm"]<1e-8
        for index,key in enumerate(study.wall.refinement.METRICS,start=2):
            peak=max(x["samples"],key=lambda sample:sample[index])
            assert peak[index]==x["peaks"][key][key] and peak[:2]==[x["peaks"][key]["time_s"],x["peaks"][key]["side"]]


def test_reversal_deltas_and_failed_case_handling():
    r=report()
    src=study.wall.base.retime.policy.segments.load(*study.SOURCE)
    _,pairs=study.selections(src)
    assert study.compare(r["runs"],pairs)==r["comparisons"]
    for k in study.wall.refinement.METRICS:
        for label, pair in pairs.items():
            # Direct differences of worst absolute responses, without matching the winning policies.
            results=[]
            for shape,offset in zip(("50x70x2","40x80x2"),pair,strict=True):
                results.append(max(x["peaks"][k][k] for x in r["runs"] if x["nominal_shape"]==shape and tuple(x["offset_mm"])==offset))
            assert r["comparisons"][label][k]["tall_minus_short"] == results[1]-results[0]
    failed=copy.deepcopy(r["runs"])
    next(x for x in failed if x["nominal_shape"]=="40x80x2" and x["offset_mm"]==[-.2]*3)["failure"]={"status":"travel_stop"}
    assert study.compare(failed,pairs)["reversal"]["peak_stress_pa"] is None
    with pytest.raises(ValueError,match="Missing policy"):
        study.compare(failed[1:],pairs)
