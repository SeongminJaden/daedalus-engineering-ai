import json
import math

import pytest

from projects.manipulator import embodiment_fixture_section_early_structure as s


def test_incomplete_structural_trajectory_rejected(monkeypatch):
    monkeypatch.setattr(s, "trial", lambda *args, **kwargs: {})
    with pytest.raises(ValueError, match="replay differs"):
        s.replay(("panel_rows-01", 0., {}, 0., 1., 1e-6))


def test_structural_samples_and_stiffness_match_four_rigid_controls():
    report = json.loads((s.ref.ROOT / "embodiment-fixture-section-early-structure-v1.json").read_bytes())
    controls = {}
    for phase, name, sha in [(0., "early-hold", s.ZERO_SHA), (.5, "early-phase", s.HALF_SHA)]:
        archive = s.ref.frozen(f"embodiment-fixture-section-{name}-v1.json", sha)
        controls.update({(row["task_id"], phase): row for row in archive["cases"]})
    rows = report["cases"]
    assert len(rows) == len({r["trace_sha256"] for r in rows}) == len(controls) == 4
    assert {(r["task_id"], r["velocity_phase"]) for r in rows} == set(controls)
    for row in rows:
        control = controls[row["task_id"], row["velocity_phase"]]
        assert row["exact_rigid_replay"] and row["sample_count"] == 768
        assert row["prehold_sha256"] == control["prehold_sha256"]
        assert row["rigid_dwell"] == control["early_only"]["criterion"]
        result = row["structure"]
        assert result["width_height_wall_mm"] == [80, 100, 6]
        for peak in result["peaks"].values():
            assert 0 <= peak["tick"] < 768
            assert peak["time_s"] == peak["tick"] / 192
            assert math.dist(peak["tool_vector_local_m"], (0, 0, 0)) == pytest.approx(peak["displacement_m"])
        assert result["specified_support_passes"] == (result["peaks"]["specified_support"]["displacement_m"] <= report["budget_m"])
        assert row["stiffness_change_vs_row02_blend_nm_rad"] == result["minimum_nm_rad"] - report["prior_row02_zero_blend_nm_rad"]
    assert report["common_minimum_nm_rad"] == max(r["structure"]["minimum_nm_rad"] for r in rows)
