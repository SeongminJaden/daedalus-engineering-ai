import json

import pytest
from projects.manipulator import embodiment_radial_vertical_wall_entry_transfer as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_factorial_has_exact_refs_and_unique_runs(report):
    assert [r["task"]["demo_id"] for r in report["rows"]] == ["vertical_approach-01","vertical_approach-02"]
    assert len({r["initial_state_sha256"] for r in report["rows"]}) == 2
    assert len({r["references_sha256"] for r in report["rows"]}) == 2
    runs = [s for r in report["rows"] for s in r["by_wall_mm"].values()]
    assert len({s["trace_sha256"] for s in runs if s is not None}) == sum(s is not None for s in runs)
    for width in ("3.5","4.0"):
        assert (width in report["eligible_wall_mm"]) == all(row["by_wall_mm"][width] and row["by_wall_mm"][width]["passes"] for row in report["rows"])


def test_same_geometry_except_wall_and_common_gates(report):
    thin,thick = report["properties"]
    assert thin["beam"]["length_m"] == thick["beam"]["length_m"]
    for k in ("outer_height_m","outer_width_m"):
        assert thin["beam"]["section"][k] == thick["beam"]["section"][k]
    assert thick["beam"]["mass_kg"] > thin["beam"]["mass_kg"]
    assert report["new_static_screen"]["sampled_pass"]
    for row in report["rows"]:
        for run in row["by_wall_mm"].values():
            assert run["gates"]["tracking"] == (run["error_m"]<=report["limits"]["goal_limit_m"])
            assert run["gates"]["stress_pa"] == (run["peak_stress_pa"]<=report["limits"]["stress_limit_pa"])


def test_refuses_mismatched_reference_and_state():
    src = json.loads(study.prefix.ARCHIVE.read_bytes())
    row = src["rows"][0]
    run = row["run"]
    state = src["prescribed_start"]
    endpoint = row["ik"]["ik"]["retarget_q_rad"]
    with pytest.raises(ValueError,match="Unpaired"):
        study.summarize(run,state,endpoint,"wrong schedule")
    with pytest.raises(ValueError,match="Unpaired"):
        study.summarize(run,dict(state,qd_rad_s=[1.]*6),endpoint,run["references_sha256"])
