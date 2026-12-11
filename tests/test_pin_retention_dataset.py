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
