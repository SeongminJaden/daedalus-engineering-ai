"""Gauge four die bores before and after WEB USDZ conversion."""
from pathlib import Path

import numpy as np
import trimesh


def gauge(points, centre, radius):
    local = points[:, :2] - centre
    bore = np.unique(local[np.linalg.norm(local, axis=1) < 9], axis=0)
    assert len(bore) == 128
    a = bore[np.argsort(np.arctan2(bore[:, 1], bore[:, 0]))]
    edge = np.roll(a, -1, axis=0) - a
    gap = (np.linalg.det(np.stack([a, edge], axis=1)) / np.linalg.norm(edge, axis=1)).min() - 5
    np.testing.assert_allclose(gap, radius * np.cos(np.pi / 128) - 5, atol=1e-5)
    print(centre, round(gap, 6))


def main():
    path = Path('artifacts/beta/die-pair-001/die-pair-001.glb')
    scene = trimesh.Scene()
    stations = {}
    for i, name in enumerate(('die-1', 'die1', 'small', 'large')):
        centre = (i % 2 * 40, i // 2 * 40)
        radius = 4 + 2 * (i % 2)
        node = f'station_{i}'
        stations[node] = centre, radius
        die = trimesh.creation.annulus(r_min=radius/1000, r_max=.015, height=.02, sections=128)
        transform = trimesh.transformations.translation_matrix(np.array([*centre, 0])/1000)
        scene.add_geometry(die, geom_name=name, node_name=node, transform=transform)
    raw = scene.export(file_type='glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
    source = trimesh.load_scene(path)
    assert set(source.geometry) == set(scene.geometry)
    for node, spec in stations.items():
        matrix, key = source.graph[node]
        gauge(trimesh.transform_points(source.geometry[key].vertices, matrix) * 1000, *spec)

    output = path.with_suffix('.usdz')
    if output.exists():
        print("USDZ world-space gauge")
        from pxr import Gf, Usd, UsdGeom

        stage = Usd.Stage.Open(str(output))
        scale = 1000 * UsdGeom.GetStageMetersPerUnit(stage)
        for prim in Usd.PrimRange(stage.GetDefaultPrim(), Usd.TraverseInstanceProxies()):
            if not prim.IsA(UsdGeom.Mesh):
                continue
            mesh = UsdGeom.Mesh(prim)
            assert mesh.ComputeVisibility() != 'invisible'
            assert mesh.GetSubdivisionSchemeAttr().Get() == 'none'
            world = mesh.ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            points = [world.Transform(Gf.Vec3d(p)) for p in mesh.GetPointsAttr().Get()]
            gauge(np.array(points) * scale, *stations.pop(prim.GetParent().GetName()))
        assert not stations


if __name__ == '__main__':
    main()
