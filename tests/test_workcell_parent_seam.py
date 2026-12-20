import json

import pytest
import trimesh

from scripts.check_workcell_parent import CONTROL
from scripts.workcell_parent_seam import study, weld_exact


def test_seam_repair_preserves_bore_decisions_and_refuses_open_patch():
    report = study()
    merged = json.loads(CONTROL.with_name("workcell-parent-merged-v1.json").read_bytes())
    archive = json.loads(CONTROL.with_name("workcell-parent-seam-v1.json").read_bytes())
    assert report["source_sha256"] == archive["source_sha256"] == merged["source_sha256"]
    for repaired, original in zip(report["results"][:2], merged["results"], strict=True):
        assert not repaired["before_closed"] and repaired["after_closed"]
        assert repaired["merged_vertices"] == 3 and repaired["registered"] == 36
        assert repaired["blocked"] == original["blocked"]
        assert repaired["minimum_clearance_um"] == pytest.approx(original["minimum_clearance_um"], abs=1e-6)
    gap = report["results"][2]
    assert gap["merged_vertices"] == 0 and not gap["after_closed"]
    assert gap["rejection"] == "open_surface"
    assert gap["blocked"] is None and gap["minimum_clearance_um"] is None


def test_exact_weld_rejects_collapsed_triangle():
    mesh = trimesh.Trimesh([[0, 0, 0], [0, 0, 0], [1, 1, 0]], [[0, 1, 2]], process=False)
    with pytest.raises(ValueError, match="collapses"):
        weld_exact(mesh)
