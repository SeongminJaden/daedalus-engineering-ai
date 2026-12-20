import json

import pytest

from scripts.workcell_parent_bake import CONTROL, study


def test_baked_offsets_reverse_origin_only_diagnosis():
    report = study()
    archive = json.loads(CONTROL.with_name("workcell-parent-bake-v1.json").read_bytes())
    assert report["source_sha256"] == archive["source_sha256"]
    source, shifted, restored = report["results"]
    for row, expected in zip(report["results"], archive["results"], strict=True):
        assert row["placements"] == 36
        assert row["blocked"] == expected["blocked"]
        assert row["minimum_clearance_um"] == pytest.approx(expected["minimum_clearance_um"], abs=1e-6)
    assert source["max_vertex_error_um"] == shifted["max_origin_error_um"] == 0
    assert source["minimum_clearance_um"] > 396
    assert shifted["blocked"] == 36
    assert shifted["minimum_clearance_um"] < -102
    assert restored["max_origin_error_um"] == pytest.approx(500)
    assert restored["max_vertex_error_um"] < .002
    assert restored["blocked"] == 0
    assert abs(restored["minimum_clearance_um"] - source["minimum_clearance_um"]) < .002
