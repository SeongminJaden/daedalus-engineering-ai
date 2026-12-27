import copy
import pytest
from projects.manipulator import embodiment_reset_fixture_contrasts as study


def test_conditional_contrasts_and_crossing():
    report = study.audit()
    assert report["selected_on_original_indicator"] == "3.66"
    for wall, row in report["rows"].items():
        a, b, c = (row[k] for k in ("original_indicator", "yaw_indicator", "yaw_relay"))
        assert a["release_sha256"] != b["release_sha256"] == c["release_sha256"]
        assert len({x["trace_sha256"] for x in (a, b, c)}) == 3
        for k in study.METRICS:
            assert row["reset_change_on_indicator"][k] + row["fixture_change_at_yaw_reset"][k] == pytest.approx(
                c["metrics"][k] - a["metrics"][k], abs=1e-12)
        assert abs(row["reset_change_on_indicator"]["requested_nm"]) < 1e-7
        assert row["fixture_change_at_yaw_reset"]["requested_nm"] > .028
        assert row["interaction"] is None and row["original_relay"] is None
        assert a["metrics"]["requested_nm"] < 3.59 and b["metrics"]["requested_nm"] < 3.59
        assert (c["metrics"]["requested_nm"] > 3.59) == (wall == "3.66")


@pytest.mark.parametrize("field", ["release", "clock", "goal", "trace"])
def test_reject_unmatched_bridge(field):
    io = study.split.io
    matched, new, relay = [io.read(io.choice.ROOT, r) for r in (
        study.MATCHED, study.split.stations.RESET, study.split.stations.RELAY)]
    dev = matched["comparison"]["development"]
    branch = copy.deepcopy(new["rows"][0])
    original = dev["rows"]["3.60"]
    if field == "release":
        branch["release"]["q_rad"][0] += .001
    elif field == "clock":
        original["ticks"] = 48
    elif field == "goal":
        branch["result"]["assessment"]["goal_m"][0] += .001
    else:
        branch["result"]["run"]["trace"][-1]["error_m"] += .001
    with pytest.raises(ValueError):
        study.bridge(branch, original, new["protocol"], relay["rows"][0],
                     matched["comparison"]["evaluations"]["registered"]["scored"]["3.60"], dev["task"]["goal_m"])


def test_missing_measurement_remains_unknown():
    assert study.difference({"stress_pa": 90.}, {"stress_pa": 85., "requested_nm": 3.}) == {
        "stress_pa": -5., "tracking_m": None, "requested_nm": None}
