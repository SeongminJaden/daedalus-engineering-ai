import numpy as np
import pytest

from scripts import web_mirror_mount_replay as study
from scripts.prepare_mirrored_jaws import build
from scripts.prepare_animated_slide import parse, encode


def test_baked_geometry_keeps_node_pivots():
    result=study.compare(build("mirrored"),build("baked"))
    assert result["returned_jaws"]["right"]["basis_determinant"]==pytest.approx(1.)
    assert max(result["node_pivot_error_mm"].values())<1e-6


def test_changed_pivot_displacement_has_analytic_chord_length():
    p=build("baked")
    doc,b=parse(p)
    # Shift the right node and countertranslate its private geometry for unchanged rest positions.
    node=next(n for n in doc["nodes"] if n["name"]=="right")
    dx=node["matrix"][12]
    node["matrix"][12]=0.
    a=doc["accessors"][doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
    v=doc["bufferViews"][a["bufferView"]]
    buf=bytearray(b)
    vertices=np.frombuffer(buf,dtype="<f4",count=3*a["count"],offset=v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,3)
    vertices[:,0]+=dx
    a["min"]=vertices.min(0).tolist()
    a["max"]=vertices.max(0).tolist()
    result=study.compare(p,encode(doc,bytes(buf)))
    assert max(result["rest_center_difference_mm"].values())<1e-6
    assert result["node_pivot_error_mm"]["right"]==pytest.approx(50*np.sin(np.deg2rad(2.5)),abs=1e-6)
    assert max(result["source_pivot_error_mm"].values())<1e-6
