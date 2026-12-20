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


def test_common_and_local_motion_do_not_change_acceptance():
    from scripts.separator_frame import diagnose
    scene = trimesh.load_scene(DATA/"jacket-separator-001.glb",process=False)
    scene.apply_translation([.003,-.0005,.0003])
    blob = scene.export(file_type="glb")
    report = diagnose(blob)
    assert report["estimated_common_xyz_mm"] == pytest.approx([3,-.5,.3],abs=.0001)
    assert max(r["max_abs_mm"] for r in report["residuals"].values()) < .0001
    assert not report["raw_frame_pass"]
    with pytest.raises(ValueError,match="Registration"):
        check_frame(blob)
    scene.geometry["cable-4"].apply_translation([0,0,-.0006])
    result = diagnose(scene.export(file_type="glb"))
    assert result["estimated_common_xyz_mm"] == pytest.approx([3,-.5,.3],abs=.0001)
    for key,r in result["residuals"].items():
        assert r["max_abs_mm"] == pytest.approx(.6 if key=="cable-4" else 0,abs=.0001)
