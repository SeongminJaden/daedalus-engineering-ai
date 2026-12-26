import numpy as np
import pytest

from scripts.compare_complex_workcell_connectivity import surface_digest, audit


def test_surface_digest_ignores_order_but_detects_change():
    vertices=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
    faces=np.array([[0,1,2],[0,2,3]])
    digest=surface_digest(vertices,faces)
    assert digest==surface_digest(vertices[::-1],3-faces[::-1,::-1])
    vertices[0,0]+=.00001
    assert digest!=surface_digest(vertices,faces)
    with pytest.raises(ValueError):
        surface_digest(vertices,np.array([[0,1,4]]))


def test_pinned_workcell_connectivity():
    result=audit()
    assert result["unchanged_static_nodes"]==111 and not result["changed_static_nodes"]
    assert len(result["bushing_topology"])==36
    for row in result["bushing_topology"].values():
        for mesh in row.values():
            assert mesh["components"]==1 and mesh["boundary_edges"]==0
            assert mesh["nonmanifold_edges"]==mesh["degenerate_triangles"]==0


def test_comparison_preserves_missing_and_topology_changes():
    from scripts.compare_complex_workcell_connectivity import compare_rows
    a={"bushing-a":dict(surface_sha256="a",topology=dict(components=1)),
       "fixed":dict(surface_sha256="x")}
    b={"bushing-a":dict(surface_sha256="b",topology=dict(components=2)),
       "new":dict(surface_sha256="y")}
    d=compare_rows(a,b)
    assert d["missing_nodes"]==["fixed"] and d["added_nodes"]==["new"]
    assert d["changed_surface_nodes"]==["bushing-a"]
    assert d["changed_bushing_topology"]["bushing-a"]["candidate"]["components"]==2
