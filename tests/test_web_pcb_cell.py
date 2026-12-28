import io

import numpy as np
import pytest
import trimesh

from scripts import web_pcb_cell as pcb
from scripts.prepare_animated_slide import parse


@pytest.fixture(scope="module")
def asset():
    return pcb.build()


def test_standalone_glb_load_and_instancing(asset):
    scene=trimesh.load_scene(io.BytesIO(asset),file_type="glb",process=False)
    np.testing.assert_allclose(scene.extents[[0,2]],[.080,.050],atol=1e-7)
    assert len(scene.graph.nodes_geometry)==138
    for i in range(1,8):
        pose,shape=scene.graph[f"J1 pin {i}"]
        assert shape=="header-pin"
        if i>1:
            assert pose[0,3]-prev==pytest.approx(.00254)
        prev=pose[0,3]
    assert len({scene.graph[f"SMD 0 {j}"][1] for j in range(10)})==1
    assert scene.graph["SMD 0 0"][1]!=scene.graph["SMD 1 0"][1]


def test_pbr_geometry_and_polarity(asset):
    doc,_=parse(asset)
    mats={m["name"]:m["pbrMetallicRoughness"] for m in doc["materials"]}
    assert mats["Tinned termination"]["metallicFactor"]>.8
    assert mats["Molded epoxy"]["roughnessFactor"]>mats["Gold plated copper"]["roughnessFactor"]
    assert "baseColorTexture" in mats["Emerald solder mask"]
    scene=trimesh.load_scene(io.BytesIO(asset),file_type="glb",process=False)
    for i in (1,2):
        stripe=scene.graph[f"C{i} negative"][0][:3,3]
        lid=scene.graph[f"C{i} lid"][0][:3,3]
        assert stripe[0]>lid[0] and stripe[1]>lid[1]
    assert "U1 pin 1" in scene.graph.nodes_geometry


def test_artwork_coverage_and_reproduction(asset):
    receipt=pcb.inspect(asset)
    assert receipt["texture_px"]==[1920,1200] and receipt["trace_width_texels"]==5
    assert receipt["trace_pixels"]>70000 and receipt["silkscreen_pixels"]>14000
    assert receipt["instanced_triangles"]>3*receipt["unique_triangles"]
    assert pcb.build()==asset
