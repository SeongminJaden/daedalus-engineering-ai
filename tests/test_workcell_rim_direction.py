import json
import math

import numpy as np

from scripts import workcell_rim_direction as study


def test_direction_archive_preserves_unsolved_diagonals():
    report = study.report()
    assert report == json.loads((study.t.ROOT / "workcell-rim-direction-v1.json").read_bytes())
    near, deep = report["rows"]
    assert near["common_rays"] is None
    assert [int(k) for k, n in near["first_by_contact_deg"].items() if n is None] == [45, 135, 225, 315]
    assert deep["common_rays"] == 256 and len(deep["first_by_contact_deg"]) == 24
    assert study.shared_grid([]) is None
    assert study.shared_grid([[]]) is None


def test_4096_ray_miss_at_45_degrees():
    t, name = study.t, study.alias.SITE
    src = t.PRIOR.pixels.labels.load((t.ROOT / "complex-workcell-001.glb").read_bytes())
    box = t.PRIOR.bounds(src, name)
    mesh = src.geometry[name].copy()
    shift = 17e-6/math.sqrt(2)
    mesh.apply_translation([shift, 0, shift])
    lo, hi = t.check(mesh, box, 128)["depth_mm"]
    axis = box.mean(axis=0)[[0, 2]]
    arcs = t.phase.rim_arcs(mesh, axis, .00998, box[1, 1] - (lo+.05)/1000)
    a, b = max(t.phase.gaps(arcs, 4096), key=lambda p: p[1]-p[0])
    theta = (a+b)/2 + np.arange(4096)*t.phase.TAU/4096
    xz = axis + .00998*np.column_stack((np.cos(theta), np.sin(theta)))
    y, _ = t.phase.first_hits([(name, mesh)], 1, 1, *xz.T)
    assert (box[1, 1]-y.max())*1000 > hi+.05
