import json
import math

import pytest
from projects.manipulator import embodiment_behavior_clone_pose_design as m


def test_pose_grid_separation_and_signed_mass_gain():
    _, _, pair, _, nominal, actual, _ = m.previous.matched.inputs()
    start = pair["policies"]["learned"]["knots"][0]["q_rad"]
    design = m.select(nominal, actual, start)
    first, second = design["fit_measurements"]
    assert first["q_rad"] == start
    assert [math.degrees(q) for q in second["q_rad"][1:3]] == pytest.approx([-150, -30])
    assert all(row["plant_static_margin_nm"] >= 0 and nominal.within_limits(row["q_rad"])
               for row in (first, second))
    assert design["eligible"] == design["total"] == 121
    truth = actual.link("forearm").mass_kg(m.prior.DENSITY)
    for sign in (-1, 0, 1):
        error = sign*m.previous.EPS
        fit = m.previous.fit_noise(design, [error, -error])
        assert fit["mass_kg"]-truth == pytest.approx(2*error/design["separation_nm_per_kg"])
    start = list(start)
    start[1] = 2*math.pi
    with pytest.raises(ValueError, match="Original hold"):
        m.select(nominal, actual, start)


def test_signed_task_comparison_and_control_provenance():
    archive = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-pose-design-v1.json").read_text())
    m.fb.bc.verify(archive)
    original = m.fb.dynamics.load(m.ARCHIVE, m.ARCHIVE_SHA)
    assert archive["clean_runs"] == original["clean_runs"]
    assert archive["trajectory_sha256"] == original["trajectory_sha256"]
    assert archive["design"]["separation_nm_per_kg"] > 17*archive["original_separation_nm_per_kg"]
    assert set(archive["cases"]) == set(original["cases"])
    for name, case in archive["cases"].items():
        assert case["original_runs"] == original["cases"][name]["runs"]
        for old, new in zip(case["original_runs"], case["runs"], strict=True):
            assert old["plant_dt_s"] == new["plant_dt_s"]
            assert not old["checks"]["endpoint"] and new["passes"]
            assert new["passes"] == all(new["checks"].values())
            assert new["clipped_updates"] == 0 and new["requested_margin_nm"] > 0
        assert abs(case["endpoint_refinement_change_um"]) < 2
