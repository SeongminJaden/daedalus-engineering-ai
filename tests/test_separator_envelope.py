import json

import numpy as np
import pytest
import trimesh

from scripts.separator_envelope import DATA, control, extremes, jackets, study


def test_clip_interpolates_edges_with_no_interior_vertices():
    m = trimesh.Trimesh(vertices=[[0,0,0],[1,0,2],[1,1,-4]],faces=[[0,1,2]],process=False)
    lo,hi = extremes(m,(.25,.75))
    assert lo == pytest.approx([.75,.75,-3])
    assert hi == pytest.approx([.75,0,1.5])
    with pytest.raises(ValueError,match="No geometry"):
        extremes(m,(2,3))


def test_source_has_constant_extreme_edges_along_x():
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    for mesh in jackets(source).values():
        edges = mesh.vertices[mesh.edges_unique]
        for z in mesh.bounds[:,2]:
            spans = np.sort(edges[(edges[:,:,2]==z).all(axis=1),:,0],axis=1)
            end = mesh.bounds[0,0]
            for left,right in sorted(spans.tolist()):
                assert left<=end
                end = max(end,right)
            assert end==mesh.bounds[1,0]
    assert study(source)["entire_mesh"]["fixed_required_mm"] == pytest.approx(6,abs=.00001)


def test_local_offset_envelope():
    r = study(control())
    assert json.loads(json.dumps(r))==json.loads((DATA/"separator-envelope-control-v1.json").read_bytes())
    for key in ("interior","entire_mesh"):
        assert r[key]["fixed_required_mm"] == pytest.approx(7.2,abs=.00001)
        assert r[key]["shared_required_mm"] == pytest.approx(6.6,abs=.00001)
