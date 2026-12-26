import numpy as np
import trimesh

from scripts.audit_workcell_topology import topology
from scripts.check_workcell_precision_topology import audit


def test_seam_welding_and_disconnected_control():
    vertices = np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,0],[0,1,0],[-1,0,0],
                         [4,0,0],[5,0,0],[4,1,0]])
    mesh = trimesh.Trimesh(vertices=vertices, faces=[[0,1,2],[3,4,5],[6,7,8],[0,3,1]], process=False)
    row = topology(mesh)
    assert row["components"] == 2
    assert row["degenerate_triangles"] == 1
    assert row["boundary_edges"] == 7


def test_registered_precision_topology():
    result = audit()
    assert len(result["rows"]["source"]) == 36
    for key in ("12", "14"):
        assert result["rows"][key].keys() == result["rows"]["source"].keys()
        assert result["summary"][key]["changed_nodes"] == {}
        assert result["summary"][key]["totals"] == dict(components=36, boundary_edges=0,
                                                       nonmanifold_edges=0, degenerate_triangles=0)
        assert sum(r["triangles"] for r in result["rows"][key].values()) == sum(
            r["triangles"] for r in result["rows"]["source"].values())
