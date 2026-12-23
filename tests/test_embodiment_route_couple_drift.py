import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_route_couple_drift as m


def test_unit_moments_and_axis_covariance():
    link=m.design.prior.clone.bc.build_arm().link("forearm")
    s=link.genome.section
    w,h,t=s.outer_width_m,s.outer_height_m,s.wall_thickness_m
    mat=m.get_material(link.genome.material_id)
    polar=4*((w-t)*(h-t))**2*t/(2*(w+h-2*t))
    bending=(h*w**3-(h-2*t)*(w-2*t)**3)/12
    rot=np.roll(np.eye(3),1,axis=0)
    for vector,stiffness in (([1,0,0],mat.shear_modulus_pa*polar),([0,1,0],mat.youngs_modulus_pa*bending)):
        r=m.response(link,rot,rot@vector)
        np.testing.assert_allclose(r["rotation_vector_base_rad"],(rot@vector)*link.length_m/stiffness)


def test_reproduce_matched_poses_and_moment_norm():
    report=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-route-couple-drift-v1.json"
    assert report==json.loads(path.read_text())
    assert np.linalg.norm(report["couple_base_nm"])==pytest.approx(1.)
    for c in report["cases"]:
        assert len(c["rows"])==3
        for row in c["rows"]:
            for mode in ("position_only","fixed_orientation"):
                r=row[mode]["angular_response"]
                assert np.linalg.norm(r["moment_local_nm"])==pytest.approx(1.)
                assert np.hypot(r["bending_slope_rad"],r["twist_rad"])==pytest.approx(r["total_angle_rad"])
