import pytest

from projects.manipulator import embodiment_light_guide_own_release as study


def test_independent_release_carries_all_state_into_entry():
    report = study.audit()
    source = study.io.pinned(study.COMMISSION)
    assert report["release"] == source["release"]
    assert report["release_sha256"] != report["donor_release_sha256"]
    run = report["entry"]["run"]
    for key in study.base.STATE:
        assert run["trace"][0][key] == source["hold"]["trace"][-1][key]
        assert report["result"]["handoff"][key] == run["trace"][-1][key]
    assert run["trace_sha256"] == study.io.digest(run["trace"])
    assert run["trace_sha256"] != report["conditional_entry"]["trace_sha256"]
    assert report["summary"]["stress_pa"] == pytest.approx(91160.11155, abs=0.01)
    assert report["summary"]["peak_requested_nm"] < report["caps"]["requested_torque_nm"]
    assert report["summary"]["checks"]["tracking"] is True
    assert report["status"] == "passed" and report["witness"] is None


def test_release_refused_under_tighter_commissioning_gate():
    source = study.io.pinned(study.COMMISSION)
    caps = study.io.pinned(study.CONTROL)["caps"]
    start = source["movement"]["trace"][0]
    assert study.released(source, start, dict(caps, stress_pa=1)) is None
    source["hold"]["checks"]["terminal_speed"] = False
    assert study.released(source, start, caps) is None


def test_corrupt_movement_trace_refused():
    source = study.io.pinned(study.COMMISSION)
    caps = study.io.pinned(study.CONTROL)["caps"]
    source["movement"]["trace"][5]["q_rad"][0] += 0.1
    with pytest.raises(ValueError, match="Broken commissioning trace"):
        study.released(source, source["movement"]["trace"][0], caps)
