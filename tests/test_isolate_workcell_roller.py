"""Source-coordinate checks for the compact roller isolation experiment."""
import numpy as np
import pytest
import trimesh

from scripts.isolate_workcell_roller import extract, sections


def pin(z0, z1, dx=0):
    return trimesh.creation.cylinder(radius=.006, sections=24,
                                     segment=[[.6 + dx, .78, z0], [.6 + dx, .78, z1]])


def test_removed_pin_is_local_and_shift_stays_measurable():
    lost_near = sections(pin(-.405, -.4))
    assert [len(r["contours"]) for r in lost_near] == [0, 0, 0, 1, 1, 1]
    scene = trimesh.util.concatenate([pin(0, .005, dx=.012), pin(-.405, -.4)])
    paired = sections(scene)
    for i, row in enumerate(paired):
        assert len(row["contours"]) == 1
        contour = row["contours"][0]
        assert contour["closed"]
        assert contour["center_xy_m"] == pytest.approx([.612 if i < 3 else .6, .78])
        assert contour["size_xy_mm"] == pytest.approx([12., 12.])


def test_wrong_parent_digest_is_rejected(tmp_path):
    path = tmp_path / "other.glb"
    path.write_bytes(b"wrong lineage")
    with pytest.raises(ValueError, match="job 400 source"):
        extract(path, tmp_path / "out")
    assert not (tmp_path / "out").exists()
