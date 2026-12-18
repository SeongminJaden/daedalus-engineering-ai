from copy import deepcopy

import pytest

from projects.manipulator import embodiment_fixture_replication as panel
from projects.manipulator.embodiment_fixture_replay import inputs


def test_second_station_reuses_frozen_design_but_different_cartesian_datum():
    _,first,design1 = inputs("candidate")
    _,second,design2 = inputs("candidate",panel.TASK)
    assert second["split"] == "development" and first["start"] != second["start"]
    assert design1["design_sha256"] == design2["design_sha256"]
    assert design1["waypoints"][0]["q_rad"] != design2["waypoints"][0]["q_rad"]
    with pytest.raises(ValueError,match="development"):
        inputs("candidate","outside_panel")


def test_comparison_retains_failed_station():
    zero,_ = panel.controls()
    first = zero["cases"][0]
    second = deepcopy(first)
    second.update(task_sha256="other",passed_sampled_task=False,at_4s=None)
    second["criterion"]["first_confirmed_s"] = None
    compared = panel.compare_stations(first,second)
    assert compared["first_station"]["passed"] and not compared["second_station"]["passed"]
    assert compared["second_station"]["terminal_position_m"] is None
    with pytest.raises(ValueError,match="distinct"):
        panel.compare_stations(first,first)


def test_first_station_digest_guard(monkeypatch):
    monkeypatch.setattr(panel,"HALF_SHA256","wrong")
    with pytest.raises(ValueError,match="digest"):
        panel.controls()
