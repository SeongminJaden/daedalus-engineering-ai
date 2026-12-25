import numpy as np
import trimesh

from scripts.evaluate_app_surface import probe_hits


def exhaustive(mesh):
    result = []
    for x in (np.arange(17) + .37) / 17:
        for y in (np.arange(17) + .61) / 17:
            hits = []
            for index, (a, b, c) in enumerate(mesh.triangles):
                basis = np.column_stack((b[:2] - a[:2], c[:2] - a[:2]))
                if abs(np.linalg.det(basis)) < 1e-16:
                    continue
                u, v = np.linalg.solve(basis, [x - a[0], y - a[1]])
                if min(u, v, 1 - u - v) >= -1e-12:
                    hits.append((index, a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])))
            result.append(hits)
    return result


def test_spatial_index_matches_exhaustive_with_overlap_and_degenerate():
    vertices = [[0, 0, 0], [1, 0, 0], [0, 1, 0],
                [0, 0, 1], [1, 0, 1], [0, 1, 1], [.5, .5, 0]]
    mesh = trimesh.Trimesh(vertices=vertices, faces=[[0, 1, 2], [3, 4, 5], [0, 6, 6]], process=False)
    expected = exhaustive(mesh)
    actual = list(probe_hits(mesh))
    assert len(actual) == len(expected) == 289
    for (_, _, hits), ref in zip(actual, expected, strict=True):
        assert [h[0] for h in hits] == [h[0] for h in ref]
        np.testing.assert_allclose([h[2] for h in hits], [h[1] for h in ref])
    assert any(len(hits) == 2 for _, _, hits in actual)
    assert any(not hits for _, _, hits in actual)
