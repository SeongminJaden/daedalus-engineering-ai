import pytest
import trimesh

from scripts.separator_evidence import DATA, replay
from scripts.separator_frame import check_frame


def test_named_source_control():
    frame = check_frame((DATA/"complex-workcell-001.glb").read_bytes())
    assert len(frame["max_component_error_mm"])==4
    assert max(frame["max_component_error_mm"].values()) == 0


@pytest.mark.parametrize("change,reason",[
    ("scale","metre scale"),("translation","Registration"),("rotated","orientation"),
    ("missing","one node named"),("duplicate","one node named")])
def test_unregistered_input_stops_replay(tmp_path,change,reason):
    path = tmp_path/"candidate.glb"
    source = DATA/"jacket-separator-001.glb"
    if change in ("duplicate","missing"):
        blob = source.read_bytes().replace(b"cable-5",b"cable-4" if change=="duplicate" else b"cable-9")
    else:
        scene = trimesh.load_scene(source,process=False)
        if change=="scale":
            scene.apply_scale(1000.)
        elif change=="translation":
            scene.apply_translation([0,0,.0003])
        else:
            scene.apply_transform(trimesh.transformations.rotation_matrix(1.57,[0,1,0]))
        blob = scene.export(file_type="glb")
    path.write_bytes(blob)
    with pytest.raises(ValueError,match=reason):
        replay(path)
