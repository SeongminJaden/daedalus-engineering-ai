import trimesh

from scripts.check_label_roll_obj_winding import compare


def test_winding_reversal_and_duplicates():
    vertices = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
    source = trimesh.Trimesh(vertices=vertices, faces=[[0, 1, 2], [0, 1, 2]], process=False)
    result = trimesh.Trimesh(vertices=vertices, faces=[[1, 2, 0], [2, 1, 0]], process=False)
    row = compare(source, result)
    assert row["unoriented_matches"] == 2
    assert row["same_winding"] == 1
    assert row["opposite_winding"] == 1
