import json
import os
from pathlib import Path
from projects.manipulator import embodiment_grating_posture_choice as study


def test_select_rejects_shorter_failing_posture():
    rows = [dict(seed_name="a",status="static_failed",joint_change_rad=.1),
            dict(seed_name="b",status="static_pass",joint_change_rad=.5),
            dict(seed_name="c",status="static_pass",joint_change_rad=.5)]
    assert study.choose(rows[:1]) is None
    assert study.choose(rows) == "b"


def test_same_issued_point_and_static_constraints():
    path = os.environ.get("GRATING_POSTURE_REPORT")
    doc = json.loads(Path(path).read_text()) if path else study.audit()
    parent = study.io.pinned(study.prior.ARCHIVE)["target"]
    assert doc["goal_m"] == parent["protocol"]["selected_goal_m"] and doc["payload_kg"] == .15
    for r,old in zip(doc["rows"],parent["rows"],strict=True):
        witness, = old["executions"].values()
        cases = r["attempts"]
        assert cases[0]["ik"] == witness["ik"] and r["issued_command_m"] == witness["action"]["command_m"]
        assert [a["seed_name"] for a in cases] == ["carried","wrist_pitch_minus","wrist_pitch_plus","elbow_reflected"]
        assert cases[0]["loads"]["stress_pa"] > doc["limits"]["stress_pa"]
        assert r["selected"] == study.choose(cases) and r["physical_motion_passed"] is None
        for a in cases:
            if a["loads"] is not None:
                assert len(a["pairs"]) == 10
                assert (a["status"] == "static_pass") == (a["goal_error_m"] <= .0001 and
                    all(a["loads"][k] <= limit for k,limit in doc["limits"].items()) and a["checks"]["travel"]
                    and all(p["status"] == "positive_gap" for p in a["pairs"]))
