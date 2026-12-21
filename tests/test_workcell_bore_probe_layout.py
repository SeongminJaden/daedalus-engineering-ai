import json

import numpy as np

from scripts.workcell_bore_probe_layout import ROOT, NODE, layouts, load, study


def test_reference_normals_are_on_pin_radius():
    source = load((ROOT / "workcell-reuse-001.glb").read_bytes())
    probes = layouts(source.geometry[source.graph[NODE][1]])
    assert [len(p) for p in probes.values()] == [4, 8, 4, 8, 128]
    for key in ("pin_axes", "pin_octagon", "pin_normals"):
        np.testing.assert_allclose(np.linalg.norm(probes[key], axis=1), .00998, atol=1e-12)


def test_diagonal_and_axial_splits_match_archived_controls():
    result = study()
    assert result == json.loads((ROOT / "workcell-bore-probe-layout-v1.json").read_bytes())
    totals = result["translated_counts"]
    assert totals["axial"]["edge_xz"]["missed"] == 16
    assert totals["diagonal"]["edge_xz"]["missed"] == 24
    for rows in result["cases"].values():
        assert len(rows) == 41
        for row in rows:
            n = abs(row["signed_distance_um"])
            hits = row["failed_rays"]
            assert (row["gap_um"] <= 0) == (n >= 20) == bool(hits["pin_normals"])
            if n <= 10:
                assert not any(hits.values())
            if n == 20 and row["direction"] in ("XZ", "X-Z"):
                assert hits["pin_octagon"] == 0
