import json

import pytest

from projects.manipulator import embodiment_triangular_plate_validation as trial


def test_exact_regeneration():
    output = json.dumps(trial.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert (output + "\n").encode() == trial.ARCHIVE.read_bytes()


def test_matched_clocks_and_complete_roster():
    report = json.loads(trial.ARCHIVE.read_text())
    assert report["development_ticks"] == {"adapted": 24, "frozen": None}
    assert [row["request"]["goal_xyz"] for row in report["cases"].values()] == [
        [.441,.171,.030], [.465,.171,.030], [.453,.189,.030]]
    for mode in ("frozen", "adapted"):
        for counts in report["totals"][mode].values():
            assert sum(counts.values()) == 3
    for row in report["cases"].values():
        assert trial.source.digest(row["start"]) == report["start_sha256"]
        for mode in row["modes"].values():
            key = mode["execution_key"]
            if key is None:
                assert set(mode["status"].values()) <= {"excluded", "abstained"}
                continue
            assert key == trial.source.digest([row["identity"],row["start"],row["request"]["goal_xyz"],mode["decision"]["command_m"]])
            run = row["executions"][key]
            control, extended = run["control"]["run"], run["extended"]
            if control is None:
                assert set(mode["status"].values()) == {"ik_failed"}
                continue
            assert run["extended_gates"].keys() == control["checks"].keys()
            for ticks, data, checks in [(16,control,control["checks"]),(24,extended,run["extended_gates"])]:
                assert trial.prep.baseline.parity.state(data["trace"][0]) == row["start"]
                assert data["trace"][-1]["tick"] == ticks
                assert trial.source.digest(data["trace"]) == data["trace_sha256"]
                assert (mode["status"][str(ticks)] == "passed") == all(checks.values())


def test_approach_refuses_discontinuity():
    keyed = trial.source.radial.previous.pinned(trial.previous.ARCHIVE, trial.coverage.study.SHA)
    keyed["evaluation"][trial.SPEC["approach"]]["legs"][1]["start"]["qd_rad_s"][0] += .001
    with pytest.raises(ValueError, match="approach"):
        trial.achieved(keyed)
