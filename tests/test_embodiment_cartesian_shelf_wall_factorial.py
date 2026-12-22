import copy
import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_cartesian_shelf_wall_factorial as study


def report():
    return json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-shelf-wall-factorial-v1.json").read_bytes())


def test_full_roster_strict_pairing_and_all_six_archived_cells():
    r = report()
    load = study.wall.base.retime.policy.segments.load
    old = load(*study.SOURCE)
    original = load(*study.wall.refinement.SOURCE)
    assert r["sources"][study.SOURCE[0]] == study.SOURCE[1]
    assert len(r["cells"]) == 12
    assert {(c["wall_mm"],c["policy"],c["forearm_delta_m"]) for c in r["cells"]} == {
        (t,p,d) for t in (2,3,4) for p in ("teacher","clone") for d in (-.02,.02)}
    assert sum(c["origin"]=="new_replay" for c in r["cells"]) == 6
    for c in r["cells"]:
        parent, = (p for p in original["cases"] if (p["record_id"],p["policy"])==(c["record_id"],c["policy"]))
        assert c["reference_sha256"]==parent["reference_sha256"] and c["base_design_sha256"]==parent["design_sha256"]
        assert c["segment_s"]==2*parent["retiming"]["minimum_common_segment_s"]
        if c["origin"]=="previous_wall_archive":
            control, = (w for w in old["walls"] if w["wall_mm"]==c["wall_mm"])
            assert c["runs"]==control["runs"] and c["design_sha256"]==control["design_sha256"]
        for run,baseline in zip(c["runs"],parent["trials"][0]["runs"],strict=True):
            assert run["sites"][0]==baseline["sites"][0] and [s["time_s"] for s in run["sites"]]==[i*c["segment_s"] for i in range(3)]
            if c["wall_mm"]==4:
                assert run["structural_sha256"]==study.wall.digest(baseline)
                assert run["feedback_sha256"]==baseline["source_run_sha256"]
            assert run["sites"][0]["passes"] and run["failure"] is None
            assert run["max_deadline_discrepancy_m"]<=1e-12 and run["max_elbow_residual_nm"]<=1e-8


def test_factorial_contrasts_and_missing_reference():
    r = report()
    assert r["contrasts"] == study.interactions(r["cells"])
    for row in r["contrasts"]:
        # Compute the 3-way difference directly from the eight individual stress observations.
        signed_sum = 0.
        for c in r["cells"]:
            if c["wall_mm"] not in (row["wall_mm"],4):
                continue
            signs = (1 if c["wall_mm"] != 4 else -1, 1 if c["policy"]=="clone" else -1,
                     1 if c["forearm_delta_m"]>0 else -1)
            run = next(x for x in c["runs"] if x["plant_hz"]==row["plant_hz"])
            signed_sum += signs[0]*signs[1]*signs[2]*run["peaks"]["peak_stress_pa"]["peak_stress_pa"]
        assert row["three_way_long_minus_short_policy_interaction"]["peak_stress_pa"] == pytest.approx(signed_sum,abs=1e-8)
    cells=copy.deepcopy(r["cells"])
    next(c for c in cells if c["wall_mm"]==4 and c["policy"]=="clone" and c["forearm_delta_m"]>0)["runs"]=None
    assert all(x["three_way_long_minus_short_policy_interaction"] is None for x in study.interactions(cells))
    with pytest.raises(ValueError,match="factorial"):
        study.interactions(cells[1:])


def test_missing_knots_preserve_explicit_unassessed_wall():
    load = study.wall.base.retime.policy.segments.load
    c = copy.deepcopy(load(*study.wall.refinement.SOURCE)["cases"][0])
    route = next(x for x in load(*study.wall.base.retime.SOURCE)["records"] if x["record_id"]==c["record_id"])
    catalog = next(x for x in load(*study.wall.CATALOG)["cases"] if x["forearm_change_m"]==c["forearm_delta_m"])
    c["knot_statuses"][-1] = "unreachable"
    c["retiming"] = dict(status="missing_waypoint",minimum_common_segment_s=None)
    missing = dict(segment_s=None,runs=None)
    result = study.evaluate(c,route,missing,missing,catalog["walls"][0],None)
    assert result["runs"] is None and result["origin"] == "unassessed_reference"
    assert result["knot_statuses"][-1]=="unreachable" and result["retiming_status"]=="missing_waypoint"
