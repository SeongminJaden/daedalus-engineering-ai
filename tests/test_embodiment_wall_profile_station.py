from copy import deepcopy
import json

from projects.manipulator import embodiment_wall_profile_station as s


def test_station_and_schedule_are_forwarded(monkeypatch):
    monkeypatch.setattr(s.prior.pilot, "simulate", lambda n, **kwargs: (n, kwargs))
    fractions = [0.35, 2 / 3, 0.96, 1.]
    assert s.replay(fractions) == (4, dict(wall_mm=5.94, adoption_fractions=fractions,
                                          task_id="panel_rows-02", task_sha256=s.TASK_SHA))


def test_failed_transfer_remains_in_comparison():
    old = s.prior.ref.frozen("embodiment-wall-profile-screen-v1.json", s.upper.LOWER_SHA)["cases"][0]
    control = s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", s.prior.CONTROL_SHA)
    failed = deepcopy(old["trial"])
    failed.update(sample_count=42, joint_pass=False)
    failed["rigid"]["completed"] = False
    result = s.compare(old, failed, control)
    assert not result["both_stations_pass"] and not result["verdict"]["all_pass"]
    assert result["station01_verdict"]["all_pass"] and result["station02_minus_station01"] == {}


def test_result_compares_same_geometry_and_frozen_vectors():
    result = json.loads((s.prior.ref.ROOT / "embodiment-wall-profile-station-v1.json").read_bytes())
    first = s.prior.ref.frozen("embodiment-wall-profile-screen-v1.json", s.upper.LOWER_SHA)
    control = s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", s.prior.CONTROL_SHA)
    assert result["task_sha256"] == s.TASK_SHA != first["task_sha256"]
    assert result["common_prefix_and_fit_verified"] and len(result["cases"]) == len(first["cases"]) == 2
    for old, new in zip(first["cases"], result["cases"], strict=True):
        trial = new["trial"]
        assert trial["forearm_mass_kg"] == old["trial"]["forearm_mass_kg"]
        assert trial["run"]["width_height_wall_mm"] == [80, 100, 5.94]
        assert new == s.compare(old, trial, control)
