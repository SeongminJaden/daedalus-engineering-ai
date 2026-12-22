import copy
import json

import pytest
from pathlib import Path

from projects.manipulator import embodiment_cartesian_shelf_feedback as study


def sources():
    load = study.base.retime.policy.segments.load
    return load(*study.base.retime.SOURCE), load(*study.base.SOURCE)


def test_shelf_inputs_deadlines_and_clock_match_both_controllers():
    report = json.loads((Path(__file__).resolve().parents[1] /
                         "docs/physical_ai/embodiment-cartesian-shelf-feedback-v1.json").read_bytes())
    routes, timings = sources()
    parents = {r["record_id"]:r for r in routes["records"] if r["task"] == "shelf_lift"}
    bounds = {r["record_id"]:r["policies"] for r in timings["results"]}
    assert report["sources"] == dict((study.base.retime.SOURCE,study.base.SOURCE,study.PANEL_SOURCE))
    assert (report["teacher_sha256"], report["checkpoint_sha256"]) == (routes["teacher_sha256"], routes["checkpoint_sha256"])
    assert {(c["forearm_delta_m"],c["policy"]) for c in report["cases"]} == {
        (delta,p) for delta in (-.02,.02) for p in ("clone","teacher")}
    for c in report["cases"]:
        r = parents[c["record_id"]]
        assert r["task_id"] == c["task_id"] == study.SHELF_ID and r["split"] == c["split"] == "held_out"
        assert r["design_sha256"] == c["design_sha256"]
        assert study.base.retime.policy.learned.bc._digest(r["policies"][c["policy"]]) == c["reference_sha256"]
        assert c["segment_s"] == 2*bounds[c["record_id"]][c["policy"]]["minimum_common_segment_s"]
        assert [pair["plant_hz"] for pair in c["runs"]] == [400,800]
        for pair in c["runs"]:
            a, b = pair["instantaneous"], pair["position_targeted"]
            assert all(old["error_m"] > new["error_m"] > .001
                       for old,new in zip(a["sites"][1:],b["sites"][1:],strict=True))
            if c["forearm_delta_m"] > 0 and c["policy"] == "clone" and pair["plant_hz"] == 800:
                assert b["sites"][-1]["error_m"] * 1000 == pytest.approx(1.004195, abs=1e-6)
            for name in ("instantaneous","position_targeted"):
                run = pair[name]
                assert run["sites"][0] == pair["instantaneous"]["sites"][0]
                assert [s["time_s"] for s in run["sites"]] == [i*c["segment_s"] for i in range(3)]
                assert [cmd["time_s"] for cmd in run["commands"]] == study.base.command_times(2*c["segment_s"])
                assert run["passes_all"] == all(s["error_m"] <= .001 for s in run["sites"])
                assert run["clipped_commands"] == sum(cmd["clipped"] for cmd in run["commands"])


def test_missing_knot_or_unbounded_timing_preserves_null():
    routes, timings = sources()
    route = copy.deepcopy(next(r for r in routes["records"] if r["task"]=="shelf_lift"))
    timing = next(r for r in timings["results"] if r["record_id"]==route["record_id"])["policies"]["teacher"]
    blocked = {**timing, "status":"no_positive_feasible_scale","minimum_common_segment_s":None}
    assert study.evaluate(route,"teacher",blocked)["runs"] is None
    row = route["policies"]["teacher"]["rows"][-1]
    row["passes"] = False
    row["ik"]["position_status"] = "unreachable"
    result = study.evaluate(route,"teacher",timing)
    assert result["segment_s"] is result["runs"] is None
    assert result["knot_statuses"][-1] == "unreachable"
