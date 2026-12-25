import numpy as np
import pytest

from scripts.audit_app_spatial_texture import compare, spatial_samples
from scripts.audit_app_stress_texture import reference


def test_identity_spatial_texture_and_geometry():
    blob = reference("surface-128-512.glb")
    result = compare("surface-128-512.glb",blob,0)
    assert result["status"] == "measured" and result["paired_probes"] == 289
    assert result["max_rgb_error"] == result["max_uv_error"] == result["max_height_delta_mm"] == 0
    with pytest.raises(ValueError,match="tolerance"):
        compare("surface-128-512.glb",blob,True)


def test_spatial_interpolation_does_not_require_vertex_coincidence(monkeypatch):
    import scripts.audit_app_spatial_texture as audit
    class Mesh:
        faces = np.array([[0,1,2]])
    class Image:
        size = (2,2)
        width = height = 2
        def getpixel(self, xy):
            return (xy[0]*255,xy[1]*255,0)
    uv = np.array([[0.,0.],[1.,0.],[0.,1.]])
    monkeypatch.setattr(audit,"surface",lambda blob:(Mesh(),uv,Image()))
    monkeypatch.setattr(audit,"probe_hits",lambda mesh:iter([
        (.2,.3,[(0,(.5,.2,.3),0.)]),
        (.4,.4,[(0,(.2,.4,.4),0.),(0,(.2,.4,.4),.01)]),
        (.9,.9,[])]))
    rows = spatial_samples(b"synthetic")
    assert rows[0]["uv"] == pytest.approx([.2,.3])
    assert rows[1]["status"] == "ambiguous_surface_or_uv"
    assert rows[2]["status"] == "missing_surface"


def test_texture_flip_detected_without_geometry_change():
    import io
    import trimesh
    from PIL import Image

    blob = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    material = next(iter(scene.geometry.values())).visual.material
    material.baseColorTexture = material.baseColorTexture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    result = compare("surface-128-512.glb",scene.export(file_type="glb"),2)
    assert result["status"] == "measured"
    assert result["max_height_delta_mm"] < .001
    assert result["max_uv_error"] < 1e-6
    assert result["probes_above_rgb_tolerance"] > 0
    assert result["max_image_delta"] > 0 and result["max_mapping_delta"] < 1e-6


def test_uv_remap_is_separated_from_image_change():
    import io
    import trimesh

    blob = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    mesh = next(iter(scene.geometry.values()))
    mesh.visual.uv[:, 0] = 1 - mesh.visual.uv[:, 0]
    result = compare("surface-128-512.glb",scene.export(file_type="glb"),2)
    assert result["status"] == "measured"
    assert result["max_image_delta"] == 0
    assert result["max_mapping_delta"] > 0
    assert result["max_uv_error"] > .5
    for row in result["rows"]:
        assert np.isfinite(row["image_delta_rgb"]).all()


def test_hotspots_use_four_neighbor_adjacency_and_ignore_missing():
    from scripts.audit_app_spatial_texture import hotspots
    rows = [dict(x=0,y=0,max_rgb_error=9),dict(x=1,y=0,max_rgb_error=7),
            dict(x=1,y=1,max_rgb_error=6),dict(x=2,y=2,max_rgb_error=8),
            dict(x=0,y=1),dict(x=2,y=0,max_rgb_error=1)]
    groups = hotspots(rows,2)
    assert [g["probes"] for g in groups] == [3,1]
    assert groups[0]["x_range_m"] == [0,1]
    assert groups[1]["max_rgb_error"] == 8


def test_height_shift_is_detected_even_when_texture_matches():
    import io
    import trimesh
    blob = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    mesh = next(iter(scene.geometry.values()))
    vertices = mesh.vertices.copy()
    vertices[:,2] += .001
    mesh.vertices = vertices
    result = compare("surface-128-512.glb",scene.export(file_type="glb"),2)
    assert result["status"] == "measured"
    assert result["max_height_delta_mm"] == pytest.approx(1,abs=1e-5)
    assert result["height_hotspots"][0]["probes"] == 289
    assert not result["rgb_hotspots"]
    with pytest.raises(ValueError,match="height tolerance"):
        compare("surface-128-512.glb",blob,2,float("nan"))
