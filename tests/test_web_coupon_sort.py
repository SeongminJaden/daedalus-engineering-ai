import numpy as np
import pytest

from scripts.web_coupon_sort import build, inspect, load


def test_shared_plate_registration():
    raw = build()
    assert raw == build()
    scene = load(raw)
    assert len(scene.graph.nodes_geometry) == 149
    assert scene.graph['forward'][1] == scene.graph['reverse'][1]
    assert sum(len(scene.geometry[scene.graph[n][1]].faces)
               for n in scene.graph.nodes_geometry) == 500218
    assert len(list(inspect(scene))) == 2
    scene.geometry['coupon'].visual.uv[:, 0] += 10/640
    with pytest.raises(ValueError, match='Notch mismatch'):
        list(inspect(scene))


def test_lost_half_turn():
    scene = load(build())
    pose = np.eye(4)
    pose[:3, 3] = [.75, .80, -.2]
    scene.graph.update(frame_to='reverse', matrix=pose, geometry='coupon')
    with pytest.raises(ValueError, match='Bore mismatch'):
        list(inspect(scene))


def test_bore_measurement_without_object_names():
    from scripts.web_coupon_sort import measure_bores

    mesh = load(build()).to_mesh()
    mesh.unmerge_vertices()
    mesh.faces = mesh.faces[::-1]
    mesh.apply_translation([.00006, 0, .00006])
    rows = measure_bores(mesh)
    assert [r[2] for r in rows] == pytest.approx([.06*np.sqrt(2)]*2, abs=.0001)
    mesh.apply_translation([.00002, 0, .00002])
    assert all(error > .1 for _, _, error in measure_bores(mesh))
    mesh.apply_translation([0, .005, 0])
    with pytest.raises(ValueError):
        measure_bores(mesh)


def test_pin_detects_cap_above_midplane():
    import trimesh
    from scripts.web_coupon_sort import gauge_clearances, measure_bores

    mesh = load(build()).to_mesh()
    expected = 5*np.cos(np.pi/64) - 4.9
    assert list(dict(gauge_clearances(mesh)).values()) == pytest.approx([expected]*2, abs=1e-5)
    cap = trimesh.creation.box(extents=[.011, .0001, .011])
    cap.apply_translation([.3022, .8025, -.184])
    blocked = trimesh.util.concatenate([mesh, cap])
    assert all(error < .001 for _, _, error in measure_bores(blocked))
    assert dict(gauge_clearances(blocked)) == pytest.approx(
        {'forward': -4.9, 'reverse': expected}, abs=1e-5)


def test_paint_on_anonymous_obj_with_resized_texture():
    import io
    import trimesh
    from PIL import Image
    from scripts.web_coupon_sort import measure_paint

    scene = load(build())
    material = scene.geometry['coupon'].visual.material
    material.baseColorTexture = material.baseColorTexture.resize(
        (1280, 640), Image.Resampling.NEAREST)
    plates = trimesh.Scene([m for m in scene.dump() if m.metadata['name'] == 'coupon'])
    obj, files = trimesh.exchange.obj.export_obj(plates, return_texture=True)
    returned = trimesh.load_scene(io.BytesIO(obj.encode()), file_type='obj',
                                  resolver=trimesh.resolvers.ZipResolver(files), process=False)
    assert not {'forward', 'reverse'}.intersection(returned.graph.nodes_geometry)
    assert measure_paint(returned) == {'forward': [79, 236, 236], 'reverse': [79, 236, 236]}
    for mesh in returned.geometry.values():
        mesh.visual.uv[:, 0] += 10/640
    assert measure_paint(returned)['forward'][0] == 236
