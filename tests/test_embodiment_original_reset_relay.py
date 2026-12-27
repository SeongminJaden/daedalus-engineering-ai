import copy
import json
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_original_reset_relay as study


@pytest.fixture(scope="module")
def records():
    archive = os.getenv("ORIGINAL_RESET_RELAY_ARCHIVE")
    report = json.loads(Path(archive).read_bytes()) if archive else study.audit()
    return report, study.io.pinned(study.CONTROL)


def test_both_original_releases_and_independent_interactions(records):
    report, parent = records
    assert set(report["rows"]) == {"3.60","3.66"}
    old = study.io.pinned(study.contrasts.split.stations.RELAY)
    for (wall, data), ref in zip(sorted(report["rows"].items()), (study.cap.NOMINAL,study.cap.previous.CONTROL), strict=True):
        release = study.cap.verify_release(study.io.pinned(ref))
        ctl = parent["rows"][wall]
        row = data["result"]
        registration = data["registration"]
        p = registration["body"]
        assert p["selected_goal_m"] == report["goal_m"] == old["registration"]["body"]["selected_goal_m"]
        assert study.io.digest(p) == registration["sha256"] and len(p["candidates"]) == 1
        assert p["starts"] == [row["start"]] and row["start"]["release_sha256"] == study.io.digest(release)
        assert row["start"]["release_sha256"] != ctl["yaw_relay"]["release_sha256"]
        assert p["history_sha256"] == old["registration"]["body"]["history_sha256"]
        run = row["run"]
        assert row["assessment"]["passed"] and all(run["checks"].values())
        assert all(run["trace"][0][k] == v for k,v in release.items()) and run["ticks"] == 64
        for k in study.contrasts.METRICS:
            reset_relay_change = ctl["yaw_relay"]["metrics"][k] - row["assessment"]["metrics"][k]
            expected = reset_relay_change - ctl["reset_change_on_indicator"][k]
            assert data["reset_by_fixture"][k] == pytest.approx(expected,abs=1e-12)
        torque = run["peak_requested_nm"]
        assert (torque > 3.59) == (wall == "3.66")


def test_unobserved_cell_preserves_null_interaction(records):
    report, parent = records
    r = report["rows"]["3.66"]["result"]
    withheld = dict(r,run=None,assessment=dict(metrics=None,trace_sha256=None))
    result = study.contrasts_for_run(parent["rows"]["3.66"],withheld)
    assert all(x is None for x in result["reset_by_fixture"].values())
    with pytest.raises(ValueError,match="Missing relay trace"):
        study.contrasts_for_run(parent["rows"]["3.66"],dict(r,run=None))


def test_tampered_release_and_trace_refused(records):
    report,parent = records
    r = copy.deepcopy(report["rows"]["3.60"]["result"])
    with pytest.raises(ValueError,match="Different original release"):
        study.contrasts_for_run(parent["rows"]["3.66"],r)
    r["run"]["trace"][-1]["error_m"] += .001
    with pytest.raises(ValueError,match="Changed relay trace"):
        study.contrasts_for_run(parent["rows"]["3.60"],r)
