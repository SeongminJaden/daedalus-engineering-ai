import json

import pytest
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_commissioning_parity as study


def control():
    return study.source.radial.previous.pinned(study.ARCHIVE.with_name("embodiment-lateral-rotor-commission-v1.json"),
                                             study.ROTOR_SHA)["movement"]


def test_archive_regenerates_without_integrating(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Parity audit invoked dynamics")
    monkeypatch.setattr(commission, "phase", forbidden)
    result = study.audit()
    assert (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode() == study.ARCHIVE.read_bytes()
    for drive, c in result["cases"].items():
        assert c["movement"]["six_axis_commands"] + c["hold"]["six_axis_commands"] == 80
        assert c["movement"]["terminal_sha256"] == c["hold"]["start_sha256"]
        assert c["proven_release_sha256"] == c["identity"]["start_sha256"]
        assert c["full_prefix_pass"] == ("ak10" in drive)
        assert [m["status"] for m in c["linked_task_marks"]] == (["passed", "passed"] if "ak10" in drive else ["failed", "blocked"])


def test_first_binding_command_refuses_release():
    phase = control()
    cap = 3.0
    witness = next((row["tick"], i) for row in phase["trace"][:-1]
                   for i, applied in enumerate(row["command"]["applied_nm"]) if abs(applied) > cap)
    result = study.check_phase(phase, study.state(phase["trace"][0]), 64, 4., cap)
    assert (result["first_change"]["tick"], result["first_change"]["axis"]) == witness
    assert not result["equivalent"] and result["terminal_sha256"] is result["checks"] is None


def test_missing_command_or_different_start_is_rejected():
    phase = control()
    with pytest.raises(ValueError):
        study.check_phase(phase, {}, 64, 4., 3.5)
    state = study.state(phase["trace"][0])
    phase["trace"][5]["command"] = None
    phase["trace_sha256"] = study.source.digest(phase["trace"])
    with pytest.raises(ValueError, match="Missing six-axis command"):
        study.check_phase(phase, state, 64, 4., 3.5)
