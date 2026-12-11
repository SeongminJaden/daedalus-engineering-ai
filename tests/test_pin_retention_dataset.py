import json
from pathlib import Path

import pytest

from scripts.export_pin_retention_dataset import records

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_site_labels_are_computed_from_sections_and_require_matching_geometry():
    depth = json.loads((DATA / "workcell-web-400-pin-bank-depth.json").read_text())
    sections = json.loads((DATA / "workcell-web-400-pins.json").read_text())
    for row in depth["sites"]:
        row["section_trace_at_three_stations"] = True
    rows = records(depth, sections)
    assert rows == [json.loads(line) for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    assert len(rows) == 48 and sum(row["retained_at_three_sections"] for row in rows) == 4
    sections["export"]["sha256"] = "different"
    with pytest.raises(ValueError, match="Different export"):
        records(depth, sections)


def test_archived_rasters_reproduce_paired_features_without_mesh_dependencies():
    import numpy as np

    rows = [json.loads(line) for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    with np.load(DATA / "workcell-web-400-pin-rasters.npz", allow_pickle=False) as data:
        assert data["site"].tolist() == [r["site"] for r in rows]
        assert data["source_pin_mask"].dtype == np.bool_
        assert data["source_pin_mask"].shape == (48, 32, 48)
        np.testing.assert_array_equal(data["target_world_m"], [r["target_world_m"] for r in rows])
        assert data["pitch_m"] == .0005
        for asset in ("source", "export"):
            assert {row[f"{asset}_sha256"] for row in rows} == {str(data[f"{asset}_sha256"])}
        source, removed, export, masks = (data[k] for k in ("source_y_m", "removed_y_m", "export_y_m", "source_pin_mask"))
        for before, control, after, mask, row in zip(source, removed, export, masks, rows):
            assert mask.sum() == row["source_pin_rays"]
            assert np.isfinite(after[mask]).sum() == row["export_finite_hits"]
            delta = (before[mask] - after[mask]) * 1000
            np.testing.assert_allclose(np.percentile(delta, [0, 50, 100]), row["source_minus_export_depth_mm"])
            assert (abs(delta) <= 1).sum() == row["rays_within_1mm_of_source"]
            assert (abs(after[mask] - control[mask]) * 1000 <= 1).sum() == row["rays_within_1mm_of_removal_control"]


def test_relief_detector_replays_crop_failure_and_cancels_height_offset():
    import numpy as np
    from scripts.evaluate_workcell_pin_relief import evaluate, relief_mm

    result = evaluate(DATA / "workcell-web-400-pin-rasters.npz",
                      DATA / "workcell-web-400-pin-retention.jsonl")
    assert result["threshold_mm"] == pytest.approx(22.75338877)
    for row in result["export_results"]:
        retained = 4 if row["trim_pixels_each_edge"] <= 11 else 0
        assert (row["true_positive"], row["false_negative"]) == (retained, 4 - retained)
        assert (row["true_negative"], row["false_positive"]) == (44, 0)
    patch = np.arange(48).reshape(1, 6, 8) * 0.001
    np.testing.assert_allclose(relief_mm(patch), relief_mm(patch + 3.2))


def test_shifted_windows_use_common_grid_and_world_z_direction():
    from scripts.evaluate_workcell_pin_relief import evaluate

    report = evaluate(DATA / "workcell-web-400-pin-rasters.npz",
                      DATA / "workcell-web-400-pin-retention.jsonl", registration=True)
    for group, expected in zip(report["registration"], [289, 185, 139], strict=True):
        positions = {(r["x_px"], r["z_px"]): (r["false_positive"], r["false_negative"])
                     for r in group["offsets"]}
        assert positions.keys() == {(x, z) for x in range(-8, 9) for z in range(-8, 9)}
        assert sum(pair == (0, 0) for pair in positions.values()) == expected
        if group["patch_shape"] == [10, 26]:
            assert positions[-2, 4] == (0, 1)
            assert positions[-2, -4] == (0, 0)


def test_crown_registration_replays_error_maps_in_world_axis_order():
    import numpy as np
    from scripts.evaluate_crown_registration import evaluate
    from scripts.measure_roller_background_transfer import crown_height_mm

    result = evaluate()
    assert result == json.loads((DATA / "workcell-web-400-crown-registration.json").read_text())
    fp, fn = (np.array(result[k]) for k in ("false_positive", "false_negative"))
    assert np.count_nonzero(fp + fn == 0) == 183
    assert np.all((fp + fn)[4:13, :] == 0)
    assert fn[3, 8] == 3 and fn[13, 8] == 0
    # Translating the raster in the opposite direction reproduces a shifted sampler.
    with np.load(DATA / "workcell-web-400-pin-rasters.npz", allow_pickle=False) as data:
        images = data["export_y_m"]
        shifted = np.roll(images, shift=(3, -2), axis=(-2, -1))
        np.testing.assert_array_equal(crown_height_mm(shifted), crown_height_mm(images, x_px=2, z_px=3))


def test_position_and_height_bounds_withhold_ambiguous_sites():
    import numpy as np
    from scripts.evaluate_crown_registration import classify_interval, evaluate
    from scripts.measure_roller_background_transfer import crown_height_mm

    with pytest.raises(ValueError, match="nonnegative"):
        evaluate(height_error_mm=-1)
    report = evaluate(height_error_mm=.1)["uncertainty"]
    rows = [json.loads(line) for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    expected = ["present" if r["retained_at_three_sections"] else "absent" for r in rows]
    assert report["sites"] == [r["site"] for r in rows]
    for window, count in zip(report["windows"], [48, 48, 44, 21, 21], strict=True):
        decisions = window["decisions"]
        assert sum(d != "indeterminate" for d in decisions) == count
        assert all(d in (t, "indeterminate") for d, t in zip(decisions, expected, strict=True))
    # A coherent upward error at both centre pixels and downward errors at
    # both flanks increase the score by twice the per-pixel error bound.
    image = np.zeros((32, 48))
    image[14:18, 23:25] += .0001
    image[14:18, 15:17] -= .0001
    image[14:18, 31:33] -= .0001
    assert crown_height_mm(image) == pytest.approx(.2)
    assert classify_interval(1., 1., 1., 0.) == "absent"


def test_relief_fallback_agrees_on_workcell_but_fails_high_backing_control():
    from scripts.check_pin_inspection_fallback import compare, reconcile

    archived = json.loads((DATA / "workcell-web-400-pin-fallback.json").read_text())
    control = archived.pop("isolated_control")
    assert compare(.1) == archived
    expected = ["present" if json.loads(line)["retained_at_three_sections"] else "absent"
                for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    assert [w["resolved"] for w in archived["windows"]] == [0, 0, 4, 27, 27]
    assert all(w["combined"] == expected for w in archived["windows"])
    for row in control["intact_source_controls"]:
        decision = reconcile(row["crown"], row["relief"])
        assert decision == row["combined"]
        if row["backing_mm"] == 740:
            assert decision == "present"
        else:
            assert decision == ("conflict" if row["max_abs_xz_px"] == 0 else "absent")
    assert reconcile("indeterminate", "indeterminate") == "indeterminate"


def test_deck_gate_preserves_workcell_calls_and_withholds_high_backing_fallback():
    from scripts.check_pin_inspection_fallback import compare, compatible_backing

    archive = json.loads((DATA / "workcell-web-400-deck-gate.json").read_text())
    controls = archive.pop("isolated_control")
    assert compare(.1, check_deck=True) == archive
    for w in archive["windows"]:
        assert all(w["deck_compatible"]) and w["gated"] == w["combined"]
    for c in controls["intact_source_controls"]:
        assert c["deck_compatible"] == (c["backing_mm"] == 740)
        expected = "indeterminate" if c["max_abs_xz_px"] and c["backing_mm"] == 775 else "present"
        assert c["gated"] == expected
    assert compatible_backing(739.125, 740.875, .125)
    assert not compatible_backing(739.124, 740.875, .125)
    assert not compatible_backing(739.125, 740.876, .125)


def test_height_datum_offset_moves_absolute_gate_but_preserves_shape_scores():
    import numpy as np
    from scripts.check_pin_inspection_fallback import compare, deck_mm
    from scripts.measure_roller_background_transfer import crown_height_mm
    from scripts.evaluate_workcell_pin_relief import relief_mm

    with np.load(DATA / "workcell-web-400-pin-rasters.npz", allow_pickle=False) as data:
        images = data["export_y_m"]
        shifted = images - .035
        np.testing.assert_allclose(deck_mm(shifted), deck_mm(images) - 35)
        np.testing.assert_allclose(crown_height_mm(shifted), crown_height_mm(images), atol=1e-10)
        np.testing.assert_allclose(relief_mm(shifted), relief_mm(images), atol=1e-10)
    for bias, admitted in [(-.866, 0), (-.865, 48), (.934, 48), (.935, 0)]:
        report = compare(.1, check_deck=True, datum_bias_mm=bias)
        assert sum(report["windows"][-1]["deck_compatible"]) == admitted
    evidence = json.loads((DATA / "workcell-web-400-datum-offset.json").read_text())
    ambiguous = [r for r in evidence["isolated_control"]["intact_source_controls"]
                 if r["backing_mm"] == 775 and r["max_abs_xz_px"] == 8]
    assert len(ambiguous) == 2 and all(r["deck_compatible"] and r["gated"] == "absent" for r in ambiguous)
