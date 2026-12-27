import pytest
from scripts.audit_obj_texture_indices import audit


def test_global_indices_and_shared_coordinates():
    result = audit("o a\nvt 0 0\nf 1/1 2/1 3/1\no b\nvt 1 1\nf 1/1 2/2 3/3\n")
    a, b = result["textured_objects"]
    assert a["invalid_corners"] == 0
    assert b["invalid_corners"] == 1
    assert b["outside_object_corners"] == 2


def test_negative_indices_are_not_silently_misclassified():
    with pytest.raises(ValueError):
        audit("o a\nvt 0 0\nf 1/-1 2/-1 3/-1\n")
