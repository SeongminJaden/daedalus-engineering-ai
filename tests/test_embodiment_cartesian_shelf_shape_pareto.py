import copy
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_cartesian_shelf_shape_pareto as study


def report():
    return json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-shelf-shape-pareto-v1.json").read_bytes())


def test_mass_matched_area_perturbed_inertia_and_frozen_controls():
    r = report()
    parent = study.wall.base.retime.policy.segments.load(*study.attribution.SOURCE)
    assert r["sources"][study.SOURCE[0]] == study.SOURCE[1]
    assert len(r["cells"])==8
    for wall in (2,4):
        expected_area = 2*wall*(120-2*wall)
        for p in ("teacher","clone"):
            old,new = (next(c for c in r["cells"] if c["policy"]==p and c["shape_id"]==f"{dim}x{wall}")
                       for dim in ("50x70","40x80"))
            assert old["mass_kg"]==new["mass_kg"] and old["area_mm2"]==new["area_mm2"]==expected_area
            assert old["reference_sha256"]==new["reference_sha256"] and old["segment_s"]==new["segment_s"]
            assert old["inertia_com_kg_m2"]!=new["inertia_com_kg_m2"] and old["beam"]["ei_z_nm2"] < new["beam"]["ei_z_nm2"]
            source = next(c for c in parent["cells"] if c["design_sha256"]==old["design_sha256"] and c["policy"]==p)
            assert old["runs"]==source["runs"] and old["design_sha256"]==new["paired_design_sha256"]
            for a,b in zip(old["runs"],new["runs"],strict=True):
                assert a["sites"][0]==b["sites"][0]
                assert [s["time_s"] for s in a["sites"]]==[s["time_s"] for s in b["sites"]]
                assert b["max_elbow_residual_nm"]<1e-8 and a["feedback_sha256"]!=b["feedback_sha256"]


def test_frontier_comparison_and_missing_or_duplicate_runs():
    r=report()
    assert study.screen(r["cells"])==r["screen"]
    scores=r["screen"]["worst_over_both_rates_and_policies"]
    # Alternative pairwise test: every other design is worse on at least one score or exactly tied.
    expected={k for k,a in scores.items() if all(a==b or any(a[obj]<b[obj] for obj in a) for b in scores.values())}
    assert set(r["screen"]["nondominated"])==expected
    broken=copy.deepcopy(r["cells"])
    broken[0]["runs"][0]["failure"]={"status":"travel_stop"}
    assert study.screen(broken)["worst_over_both_rates_and_policies"][broken[0]["shape_id"]] is None
    broken[0]["runs"].append(broken[0]["runs"][0])
    with pytest.raises(ValueError,match="rate"):
        study.screen(broken)
