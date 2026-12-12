import numpy as np
import trimesh

from scripts.compare_bushing_context import ring_alignments


def test_ring_subsets_recover_slopes_on_an_inclined_face():
    xz = np.array([[-.03, -.03], [.03, -.03], [.03, .03], [-.03, .03]])
    slope = np.array([.031, -.047])
    heights = .787 + xz @ slope
    vertices = np.column_stack([xz[:, 0], heights, xz[:, 1]])
    mesh = trimesh.Trimesh(vertices, [[0, 1, 2], [0, 2, 3]], process=False)
    fits = ring_alignments(mesh, mesh, np.array([0., .787, 0.]))["fits"]
    assert [len(fit["sites"]) for fit in fits] == [4, 4, 4, 4, 8, 8, 16]
    for fit in fits:
        np.testing.assert_allclose(fit["slope_xz"], slope, atol=1e-12)

    occluded = ring_alignments(mesh, mesh, np.array([0., .787, 0.]), occlusion=True)
    assert [arc["hidden_count"] for arc in occluded["arcs"]] == [1, 2, 4, 8]
    for arc in occluded["arcs"]:
        assert len(arc["trials"]) == 16
        for fit in arc["trials"]:
            np.testing.assert_allclose(fit["slope_xz"], slope, atol=1e-12)
