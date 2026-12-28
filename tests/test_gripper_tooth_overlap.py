import pytest
import trimesh

from scripts import gripper_tooth_overlap as study


@pytest.mark.parametrize("shift", [-3, 0, 3, 8])
def test_only_one_tooth_loses_opposing_length(shift):
    source = study.baseline.aperture.fixture()
    measured = study.overlap(study.shifted(source, shift))
    assert measured == pytest.approx([8, 8, 8-abs(shift), 8, 8, 8], abs=.00002)


def test_shift_escapes_section_screens_but_absence_does_not():
    source, shifted, absent = study.report()["rows"]
    assert shifted["screens"] == source["screens"]
    assert set(source["screens"].values()) == {"within_screen"}
    assert absent["screens"]["aperture"] == "outside_screen"
    assert absent["opposing_length_mm"][2] == 0


def test_open_surface_cannot_establish_intervals():
    mesh = trimesh.creation.box()
    mesh.update_faces(list(range(11)))
    with pytest.raises(ValueError, match="closed"):
        study.intervals(mesh, .02)
