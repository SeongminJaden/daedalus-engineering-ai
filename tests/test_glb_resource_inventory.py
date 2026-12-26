import pytest

from scripts.glb_resource_inventory import inventory, compare
from scripts.prepare_animated_slide import encode


def fixture(mode=4, count=6):
    return encode(dict(accessors=[dict(count=count)],
                       meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), mode=mode)])],
                       nodes=[dict(mesh=0), dict(mesh=0)]), b"")


def test_shared_mesh_counts_and_unknown_service_cost():
    blob = fixture()
    result = compare(blob, blob)
    assert inventory(blob)["unique_mesh_triangles"] == 2
    assert result["supplied"]["declared_node_triangles"] == 4
    assert result["byte_ratio"] == result["node_triangle_ratio"] == 1
    assert result["service_credits"] is None


@pytest.mark.parametrize("mode,count", [(1, 6), (4, 5)])
def test_unsupported_primitives_are_rejected(mode, count):
    with pytest.raises(ValueError):
        inventory(fixture(mode, count))
