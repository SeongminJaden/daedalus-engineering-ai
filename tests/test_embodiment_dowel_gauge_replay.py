import json
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_dowel_gauge_replay as module
    return module


def test_refuse_mismatched_achieved_velocities(study):
    donor = study.io.pinned(study.source.NOMINAL)
    record = study.io.pinned(study.STATIC)
    assert study.check_release(record, donor) == donor["release"]
    donor["release"]["qd_rad_s"][3] += .001
    with pytest.raises(ValueError, match="commissioning"):
        study.check_release(record, donor)


def test_independent_trials_and_physical_gate_witnesses(study):
    path = os.getenv("DOWEL_REPLAY_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.audit()
    donor = study.io.pinned(study.source.NOMINAL)
    assert report["protocol_sha256"] == study.io.digest(report["protocol"])
    assert report["counts"]["required"] == 2
    for trial, goal in zip(report["trials"], [[.456, .184, .037], [.445, .196, .045]], strict=True):
        leg = trial["outcome"]
        assert leg["goal_m"] == goal
        assert leg["start"] == donor["release"]
        run = leg["run"]
        if run is None:
            assert (leg["result"] or {}).get("handoff") is None
            continue
        assert trial["command_error_m"] is not None
        assert all(run["trace"][0][k] == x for k, x in donor["release"].items())
        assert run["trace_sha256"] == study.io.digest(run["trace"])
        assert run["peak_requested_nm"] == max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
        assert run["stress_pa"] == max(s["stress_pa"] for s in run["beam"])
        passed = all(run["checks"].values()) and all(x >= 0 for x in leg["result"]["budget_margins"].values())
        assert (leg["status"] == "passed") == passed
        assert (leg["result"]["handoff"] is not None) == passed
    assert report["counts"]["executed"] == sum(t["outcome"]["run"] is not None for t in report["trials"])
    assert report["counts"] == dict(required=2, issued=1, executed=1, passed=1)
    declined = report["trials"][1]["outcome"]
    assert declined["status"] == "abstained" and declined["ik"] is None
    assert declined["decision"]["command_m"] is None and declined["decision"]["margin_m"] > 0.
