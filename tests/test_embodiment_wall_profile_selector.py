import pytest

from projects.manipulator import embodiment_wall_profile_selector as s


@pytest.mark.parametrize(("limits", "winner"), [
    ({}, [5.94]), (dict(min_stiffness_margin_nm_rad=40000), [5.96]),
    (dict(max_displacement_um=.987), [5.98]), (dict(max_tracking_rms_mm=8.416), [5.98]),
    (dict(max_tracking_rms_mm=8.415), [])])
def test_reference(limits, winner):
    r = s.select(s.checkpoint(), **limits)
    assert r["selected_wall_mm"] == winner
    assert r["status"] == ("selected" if winner else "infeasible")
    worst = r["candidates"][0]["constraints"]["transfer_rms_mm"]
    assert worst["worst_observed"] == pytest.approx(8.417945151)
    assert worst["witnesses"] == [dict(station="panel_rows-01", wall_mm=5.94, assignment="matched", velocity_phase=0.)]


@pytest.mark.parametrize("issue", ["missing", "nan", "provenance", "unknown"])
def test_unassessed_lighter_wall(issue):
    d = s.checkpoint()
    row = d["records"][0]
    if issue == "missing":
        d["records"].pop(0)
    elif issue == "nan":
        row["metrics"]["effective_margin_nm_rad"] = float("nan")
    elif issue == "provenance":
        row["source_sha256"] = "wrong"
    else:
        row["status"] = "unknown"
    r = s.select(d)
    assert (r["status"], r["selected_wall_mm"], r["lightest_verified_wall_mm"]) == ("unknown", [], [5.96])


def test_archived_failure_tie_and_boundary():
    d = s.checkpoint()
    d["records"][0]["status"] = "fail"
    for row in d["records"]:
        if row["wall_mm"] in (5.96, 5.98):
            row["metrics"]["forearm_mass_kg"] = .788
    assert s.select(d, min_stiffness_margin_nm_rad=43409.8378677587)["selected_wall_mm"] == [5.96, 5.98]


def test_duplicate_and_invalid_limit():
    d = s.checkpoint()
    with pytest.raises(ValueError):
        s.select(d, max_tracking_rms_mm=float("inf"))
    d["records"].append(d["records"][0])
    with pytest.raises(ValueError):
        s.select(d)
