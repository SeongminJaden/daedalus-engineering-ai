import pytest
from scripts.check_label_roll_obj_index_repair import rewrite


def test_rewrite_only_registered_objects_and_preserve_normals():
    obj = "o plain\nf 1 2 3\no spool\nf 3/3/2 4/4/3 5/5/4\n"
    fixed = rewrite(obj, {"spool": (2, 0, 3)})
    assert fixed == "o plain\nf 1 2 3\no spool\nf 3/1/2 4/2/3 5/3/4\n"


def test_unexpected_reference_fails_closed():
    with pytest.raises(ValueError, match="pattern"):
        rewrite("o spool\nf 3/2 4/4 5/5\n", {"spool": (2, 0, 3)})
