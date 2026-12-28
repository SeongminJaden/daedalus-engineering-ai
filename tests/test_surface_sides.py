import pytest
import trimesh

from scripts.check_surface_sides import visible


def test_two_sided_sheet_and_inverted_winding():
    mesh = trimesh.Trimesh([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]],
                           [[0, 1, 2], [0, 2, 3]], process=False)
    assert visible(mesh, False) == {"above": 289, "below": 0}
    assert visible(mesh, True) == {"above": 289, "below": 289}
    mesh.invert()
    with pytest.raises(ValueError, match="upward"):
        visible(mesh, True)
