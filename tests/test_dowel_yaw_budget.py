from io import BytesIO
from zipfile import ZipFile

import numpy as np
import pytest
import trimesh

from scripts.dowel_yaw_budget import ARCHIVE, STACK, bore_planes, envelope, margin, study


def test_analytic_limit_and_assembly_change():
    row = envelope(60.08, dict.fromkeys(STACK, 0.))
    lo, hi = row["yaw_limit_bracket_deg"]
    angle = np.rad2deg(np.arccos((30.04**2+30**2-.05**2)/(2*30*30.04)))
    assert lo <= angle <= hi and hi-lo < 1e-7
    record = study()
    fine = record["meshes"]["fine"]["scenarios"]
    for case in (fine, record["analytic"]):
        assert case["stack"]["straight_um"] > 0
        assert case["stack"]["at_002_deg_um"] < 0
        assert case["reduced_pitch"]["at_002_deg_um"] > 0
    assert record["meshes"]["coarse"]["scenarios"]["nominal"]["yaw_limit_bracket_deg"] is None


@pytest.mark.parametrize("name", ["fine", "coarse"])
def test_mesh_against_world_space_pitch_corners(name):
    with ZipFile(ARCHIVE) as archive:
        blob = archive.read(f"dowel-{name}.glb")
    mesh = trimesh.load_scene(BytesIO(blob), file_type="glb").geometry["dowel-plate"]
    # Test the angular endpoints by displacing the axis opposite each bore shift.
    centers = []
    for a in np.deg2rad([-.02, .02]):
        for sign in (-1, 1):
            for pitch in (60.07, 60.09):
                for shift in (-.001, .001):
                    centers.append([sign*pitch/2*np.sin(a), sign*(pitch/2*np.cos(a)-shift), 0])
    _, dist, _ = trimesh.proximity.closest_point_naive(mesh.apply_scale(1000), np.array(centers))
    assert margin(.02, 60.08, STACK, bore_planes(blob)) == pytest.approx((dist.min()-5.003)*1000, abs=1e-6)


def test_alignment_inside_yaw_interval_and_invalid_pitch():
    normal = np.array([[0., 1.]])
    assert margin(.05, 60.08, STACK, [(normal, np.array([5.05]))]) == pytest.approx(1.)
    with pytest.raises(ValueError):
        margin(.05, .005, STACK)
