from hashlib import sha256

import numpy as np
import pytest

from scripts import workcell_rim_transfer as study


def test_clear_source_is_not_counted_as_covered_contact():
    raw = (study.ROOT / "complex-workcell-001.glb").read_bytes()
    result = study.report(raw, sha256(raw).hexdigest())
    assert len(result["cases"]) == 36
    assert all(c["status"] == "clear_travel" for c in result["cases"].values())
    with pytest.raises(ValueError):
        study.report(raw, "0"*64)


@pytest.mark.parametrize("um,status", [(17, "unresolved"), (18, "needs_refinement"), (20, "covered")])
def test_shifted_bore_against_direct_ray_witness(um, status):
    src = study.PRIOR.pixels.labels.load((study.ROOT / "complex-workcell-001.glb").read_bytes())
    name = "bushing-0-0"
    bounds = study.PRIOR.bounds(src, name)
    mesh = src.geometry[name].copy()
    mesh.apply_translation([um*1e-6, 0, 0])
    result = study.check(mesh, bounds, 128)
    assert result["status"] == status
    axis = bounds.mean(axis=0)[[0, 2]]
    for n in (128, 512):
        theta = np.arange(n*64)*study.phase.TAU/(n*64)
        xz = axis + .00998*np.column_stack((np.cos(theta), np.sin(theta)))
        y, _ = study.phase.first_hits([(name, mesh)], 1, 1, *xz.T)
        depths = (bounds[1, 1] - y.reshape(n, 64).max(axis=0))*1000
        assert bool(np.any(depths > result["depth_mm"][1] + .05)) == (
            status == "unresolved" or (n == 128 and status == "needs_refinement"))
