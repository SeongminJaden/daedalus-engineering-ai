import pytest
import trimesh
from scripts.prepare_hollow_block import build
from scripts import web_hollow_void_overlap as study


def test_identical_source_has_no_occupancy_difference():
    blob=build(True)
    d=study.compare(blob,blob)
    assert d["void_iou"]==1 and d["changed_occupancy_mm3"]==0


def test_translation_preserves_volume_but_changes_regions_in_both_directions():
    outer=trimesh.creation.box(extents=[.08,.06,.04])
    inner=trimesh.creation.box(extents=[.04,.03,.02])
    inner.apply_translation([.013,0,0]);inner.invert()
    moved=trimesh.util.concatenate([inner,outer]).export(file_type="glb")
    d=study.compare(build(True),moved)
    assert d["void_to_material_mm3"]==pytest.approx(600,abs=.002)
    assert d["material_to_void_mm3"]==pytest.approx(600,abs=.002)
    assert abs(d["signed_void_change_mm3"])<.002


def test_solid_and_non_box_are_rejected():
    with pytest.raises(ValueError,match="two closed"):
        study.cavity(build(False))
    with pytest.raises(ValueError,match="cuboid"):
        study.box_bounds(trimesh.creation.icosphere())
