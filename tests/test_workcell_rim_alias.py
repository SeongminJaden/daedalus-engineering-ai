import json

import numpy as np

from scripts import workcell_rim_alias as alias


def test_non_nested_counterexamples_and_direct_ray_witnesses():
    t = alias.transfer
    report = alias.report()
    assert report == json.loads((t.ROOT / "workcell-rim-alias-v1.json").read_bytes())
    scene = t.PRIOR.pixels.labels.load((t.ROOT / "complex-workcell-001.glb").read_bytes())
    box = t.PRIOR.bounds(scene, alias.SITE)
    axis = box.mean(axis=0)[[0, 2]]
    for row, small, large in zip(report["rows"][:2], [1343, 35], [2048, 128], strict=True):
        mesh = scene.geometry[alias.SITE].copy()
        mesh.apply_translation([row["translation_x_um"]*1e-6, 0, 0])
        checks = {c["rays"]: c for c in row["checks"]}
        assert row["first_covered"] == small and checks[small]["covered"]
        assert not checks[large]["covered"]
        for n in (small, large):
            theta = checks[large]["missed_phase_rad"] + np.arange(n)*alias.phase.TAU/n
            xz = axis + .00998*np.column_stack((np.cos(theta), np.sin(theta)))
            y, _ = alias.phase.first_hits([(alias.SITE, mesh)], 1, 1, *xz.T)
            depth = (box[1, 1] - y.max())*1000
            if n == small:
                assert depth <= row["depth_mm"][0] + .05
            else:
                assert depth > row["depth_mm"][1] + .05


def test_no_contact_arc_has_no_passing_layout():
    result = alias.scan([])
    assert result["first_covered"] is None
    assert all(not r["covered"] for r in result["checks"])
