import json

import pytest

from projects.manipulator import embodiment_wall_profile_assignment_transfer as s


def test_development_gate_checks_content_split_and_identity():
    ref=s.bias.prior.ref
    spec=s.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    task=next(row for row in spec["tasks"] if row["task_id"]==s.station.TASK)
    s.verify_task(task)
    for change in (dict(split="reserved"),dict(task_id="other"),dict(station_offset_mm=[0,0,0])):
        with pytest.raises(ValueError):
            s.verify_task({**task,**change})


def test_torque_geometry_and_station(monkeypatch):
    monkeypatch.setattr(s.bias.prior.pilot,"simulate",lambda n,**kw:kw)
    assert s.replay([1.])==dict(wall_mm=5.94,indicated_mm=5.92,torque_matches_physical=True,
                                task_id="panel_rows-02",task_sha256=s.station.TASK_SHA,adoption_fractions=[1.])


def test_archive_replays_all_control_statuses():
    ref=s.bias.prior.ref
    report=json.loads((ref.ROOT/"embodiment-wall-profile-assignment-transfer-v1.json").read_bytes())
    old=ref.frozen("embodiment-wall-profile-factorial-v1.json",s.FACTORIAL_SHA)
    matched=ref.frozen("embodiment-wall-profile-station-v1.json",s.STATION_SHA)
    assert report["common_torque_only_prefix_and_fit_verified"] and len(report["cases"])==2
    for i,r in enumerate(report["cases"]):
        assert r["fractions"]==matched["cases"][i]["fractions"]==old["cases"][i]["fractions"]
        for name in ("torque_only","matched"):
            assert r["station01"][name]==old["cases"][i]["comparison"][name]
            assert r["both_stations_pass"][name]==(r["station01"][name]["passed"] and r["station02"][name]["passed"])
        assert r["station02"]["matched"]["passed"]==matched["cases"][i]["verdict"]["all_pass"]
        assert r["torque_vs_matched_prefix_equal"] is False
