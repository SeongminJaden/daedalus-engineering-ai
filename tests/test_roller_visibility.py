"""Analytic orthographic depth and projected area controls."""
import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map


def test_front_surface_changes_with_view_direction():
    near, far = trimesh.creation.box([.004, .002, .004]), trimesh.creation.box([.004, .002, .004])
    near.apply_translation([0, .002, 0])
    far.apply_translation([0, -.002, 0])
    parts = [("near", near), ("far", far)]
    for toward, owner in [(1, "near"), (-1, "far")]:
        depth, names = depth_map(parts, [0, 0, 0], 1, toward, .001, (8, 8))
        mask = np.isfinite(depth)
        assert mask.sum() == 16
        assert np.allclose(depth[mask], .003)
        assert np.all(names[mask] == owner)
        reverse, _ = depth_map(parts[::-1], [0, 0, 0], 1, toward, .001, (8, 8))
        assert np.array_equal(reverse, depth)


def test_both_depth_and_attribution_preserve_occluded_pin_control():
    rail = trimesh.creation.box([.02, .02, .001])
    rail.apply_translation([0, 0, .003])
    pin = trimesh.creation.box([.005, .005, .001])
    full, names = depth_map([("pin", pin), ("rail", rail)], [0, 0, 0], 2, 1, .001, (8, 8))
    removed, _ = depth_map([("rail", rail)], [0, 0, 0], 2, 1, .001, (8, 8))
    assert np.all(names == "rail") and np.array_equal(full, removed)


def test_subpixel_phases_match_direct_rays():
    from scripts.measure_roller_visibility import phase_counts

    plate = trimesh.creation.box([.0038, .001, .0014])
    parts = [("pin", plate)]
    n, pitch, shape = 3, .001, (6, 4)
    fine, _ = depth_map(parts, [0, 0, 0], 1, 1, pitch / n, np.multiply(shape, n))
    for r in range(n):
        for c in range(n):
            target = [((c + .5) / n - .5) * pitch, 0, (.5 - (r + .5) / n) * pitch]
            coarse, _ = depth_map(parts, target, 1, 1, pitch, shape)
            assert np.array_equal(np.isfinite(coarse), np.isfinite(fine[r::n, c::n]))
    mask = np.eye(4, dtype=bool)
    assert phase_counts(mask, 1)["phases_2x2"] == 0
    mask[:2, :2] = True
    assert phase_counts(mask, 1)["phases_2x2"] == 1


def test_isolated_background_sweep_matches_independent_visibility_record():
    import json
    from pathlib import Path

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    sweep = json.loads((data / "roller-web-405-backing-plane.json").read_text())
    visibility = json.loads((data / "roller-web-405-visibility.json").read_text())
    assert sweep["sha256"] == visibility["sha256"]
    overhead = {v["pin"]: v for v in visibility["views"] if v["view"] == "overhead"}
    assert len(sweep["sites"]) == 6
    for row in sweep["sites"]:
        view = overhead[row["site"]]
        if row["condition"] == "source":
            hits = view["source_total_hits"]
            assert view["source_pin_first_hits"] == 240
            # The fifth percentile tracks the backing height; the 25th percentile
            # used by the difference stays on the intact geometry.
            np.testing.assert_allclose(np.diff(row["relief_mm"]), -np.diff(sweep["backing_plane_world_y_mm"]))
            assert row["predicted_present"] == [True, True, True, False, False, False]
        else:
            hits = (view["export_total_hits"] if row["condition"] == "export" else
                    view["source_total_hits"] - view["misses_after_pin_removal"])
            assert not any(row["predicted_present"])
            assert row["relief_mm"] == [0.] * 6
        assert row["no_hit_pixels"] == 32 * 48 - hits


def test_crown_height_cancels_flat_or_tilted_planes_and_measures_known_profile():
    import pytest
    from scripts.measure_roller_background_transfer import crown_height_mm

    z, x = np.mgrid[:32, :48] * .0005
    tilted = .740 + .02 * x + .05 * z
    # For y = -k*x², the symmetric chord lies k*offset² below its centre.
    curved = tilted - 100 * x**2
    np.testing.assert_allclose(crown_height_mm(np.stack([tilted, curved])), [0., 1.6], atol=1e-11)
    curved[14, 15] = np.nan
    with pytest.raises(ValueError, match="finite"):
        crown_height_mm(curved)


def test_rail_datum_intersection_and_registered_pin_decisions():
    import json
    from pathlib import Path
    from scripts.check_pin_inspection_fallback import datum_interval

    assert datum_interval([765., 765.125, 765., 765.125], 800., .125) == [-35., -34.875]
    assert datum_interval([765., 766., 765., 765.], 800., .125) is None
    assert datum_interval([765., float("nan"), 765., 765.], 800., .125) is None
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/roller-web-405-rail-datum.json"
    data = json.loads(path.read_text())
    control = data["isolated_control"]
    interval = datum_interval([r["observed_y_mm"] for r in control["reference_patches"]],
                              control["nominal_rail_y_mm"], data["height_error_mm"])
    assert interval == control["estimated_bias_mm"] and interval[0] <= data["datum_bias_mm"] <= interval[1]
    for row in control["intact_source_controls"]:
        assert row["registered_deck_compatible"] == (row["backing_mm"] == 740)
        ambiguous = row["backing_mm"] == 775 and row["max_abs_xz_px"] == 8
        assert row["registered_decision"] == ("indeterminate" if ambiguous else "present")
        if ambiguous:
            assert row["gated"] == "absent"


def test_paired_rail_datum_detects_reference_surface_shift():
    import json
    from pathlib import Path
    from scripts.check_pin_inspection_fallback import datum_interval

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    evidence = json.loads((data / "roller-web-405-paired-rail-datum.json").read_text())
    identity = json.loads((data / "roller-web-405-visibility.json").read_text())["sha256"]
    for row in evidence["runs"]:
        assert row["sha256"] == identity
        heights = [p["observed_y_mm"] for p in row["reference_patches"]]
        interval = datum_interval(heights, 800., row["height_error_mm"])
        assert row["estimated_bias_mm"] == interval
        contains = interval[0] <= evidence["injected_bias_mm"] <= interval[1]
        assert contains == row["contains_injected_bias"] == (row["asset"] == "source" or row["height_error_mm"] == .1)
        if row["asset"] == "export":
            np.testing.assert_allclose(heights, [765.0228405] * 4, rtol=0, atol=1e-7)
            nominal = [s for s in row["export_sites"] if s["backing_mm"] == 740]
            assert len(nominal) == 4 and all(s["registered_decision"] == "absent" for s in nominal)


def test_rail_section_withholds_thickness_for_a_single_face():
    from scripts.measure_rail_section_height import section

    slab = trimesh.creation.box([.04, .06, .04])
    slab.apply_translation([0, .77, 0])
    both = section([("rail", slab)], 0, 0)
    np.testing.assert_allclose([both["top_mm"], both["bottom_mm"], both["thickness_mm"],
                                both["midplane_mm"]], [800, 740, 60, 770])
    face = slab.submesh([np.flatnonzero(slab.face_normals[:, 1] > .99)], append=True)
    single = section([("rail", face)], 0, 0)
    assert single["coincident_rays"] == 16 and "thickness_mm" not in single


def test_rail_bench_ownership_and_topology_controls():
    from scripts.measure_rail_section_height import boundary_counts, contact_ownership

    rail = trimesh.creation.box([.04, .06, .04])
    rail.apply_translation([0, .77, 0])
    bench = trimesh.creation.box([.04, .04, .04])
    bench.apply_translation([0, .72, 0])
    top_only = rail.submesh([np.flatnonzero(rail.face_normals[:, 1] > .99)], append=True)
    assert boundary_counts(rail)["boundary_edges"] == 0
    assert boundary_counts(top_only)["boundary_edges"] == 4
    shared = contact_ownership([("r", rail)], [("b", bench)], 0, 0)
    assert shared["both"] == 16
    np.testing.assert_allclose(shared["paired_gap_um"], [0, 0], atol=1e-8)
    single = contact_ownership([("r", top_only)], [("b", bench)], 0, 0)
    assert single["bench_only"] == 16 and single["paired_gap_um"] is None


def test_contact_area_union_deduplicates_triangles_and_requires_opposing_normals():
    import pytest
    pytest.importorskip("shapely")
    from scripts.measure_rail_contact_area import horizontal_union

    slab = trimesh.creation.box([.04, .06, .02])
    slab.apply_translation([0, .77, 0])
    duplicated = trimesh.util.concatenate([slab, slab.copy()])
    lower = horizontal_union(duplicated, .74, -1)
    upper = horizontal_union(duplicated, .80, 1)
    assert lower.intersection(upper).area == pytest.approx(800.)
    assert horizontal_union(duplicated, .74, 1).is_empty


def test_detached_double_sided_cover_can_hide_a_depth_step():
    from scripts.measure_detached_rail_depth import rail_images

    rail = trimesh.creation.box([.008, .060, .004])
    rail.apply_translation([0, .770, 0])
    closed, _ = rail_images([("rail", rail)], 0, 0, (8, 4))
    roof = rail.submesh([np.flatnonzero(rail.face_normals[:, 1] > .99)], append=True)
    single, double = rail_images([("roof", roof)], 0, 0, (8, 4))
    assert not np.isfinite(single).any() and np.isfinite(double).all()
    np.testing.assert_allclose(double - closed, .060, atol=1e-12)


def test_fixed_width_runs_match_exhaustive_overlapping_window_counts():
    from scripts.measure_detached_rail_depth import error_strips

    mask = np.array([[1,1,1,0,0,1], [1,1,1,1,0,1], [0,1,1,1,0,0]], dtype=bool)
    for width in range(1, 4):
        for length in range(1, 7):
            stats = error_strips(mask, width, length)
            windows = np.lib.stride_tricks.sliding_window_view(mask, (width, length))
            assert stats["entirely_wrong_placements"] == windows.all(axis=(-1,-2)).sum()
            assert stats["total_placements"] == windows.shape[0]*windows.shape[1]
    assert error_strips(mask, 3, 2)["longest"] == {"length_px":2,"first_col":1,"first_row":0}
