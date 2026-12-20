import json
from itertools import product
import numpy as np

from projects.manipulator import embodiment_riser_tool_box as model


def test_rotations_share_exact_circumsphere_and_radii_enclosure():
    signs=np.array(list(product((-1.,1.),repeat=3)))
    for angle in model.ANGLES:
        r=model.Rotation.from_euler("z",angle,degrees=True).as_matrix()
        corners=(signs*model.HALF)@r.T
        np.testing.assert_allclose(np.linalg.norm(corners,axis=1),.125,atol=1e-15,rtol=0.)
        assert np.all(np.abs(corners)<=np.abs(r)@model.HALF+1e-15)


def test_overlap_witness_requires_strict_containment_in_both():
    link=(np.zeros(3),np.eye(3),np.ones(3))
    assert model.overlap_witness(link,(np.array([1.8,0.,0.]),np.eye(3),np.ones(3))) is not None
    assert model.overlap_witness(link,(np.array([2.,0.,0.]),np.eye(3),np.ones(3))) is None


def test_verified_comparison_and_mount_coverage():
    fb=model.sphere.sampled.feedback
    parent=fb.runner.fixture.load(model.PARENT,model.PARENT_SHA)
    d=json.loads((fb.runner.fixture.ROOT/"embodiment-riser-tool-box-v1.json").read_bytes())
    assert d["pose_sha256"]==parent["pose_sha256"]
    assert d["sphere_comparison"]==next(c for c in parent["cases"] if c["radius_mm"]==125.)
    assert {r["rotation_tool_z_deg"] for r in d["cases"]}==set(model.ANGLES)
    assert d["interval_count"]==768 and d["sample_count"]==769
    for r in d["cases"]:
        assert len(r["non_mounting"])==5 and model.sphere.MOUNT not in r["non_mounting"]
        for row in [*r["non_mounting"].values(),r["excluded_mount"]]:
            assert sum(row["status_counts"].values())==769
            if row["status"]=="separated_interpolation":
                assert row["minimum_interval_bound_m"]>0
            if row["status"]=="sampled_overlap":
                assert row["status_counts"]["envelope_overlap"]>0
    assert any(r["all_non_mounting_separated"] for r in d["cases"])
    assert any(not r["all_non_mounting_separated"] for r in d["cases"])
