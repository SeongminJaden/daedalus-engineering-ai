import json
import numpy as np
import pytest

from projects.manipulator.embodiment_fixture_curvature import ROOT, tip_response


@pytest.mark.parametrize("quadrature",[False,True])
def test_tip_response_signed_affine_force_and_couple(quadrature):
    length = .73
    ei_y, ei_z = 210., 340.
    row = dict(force_at_root_n_m=[20.,0.,0.],force_gradient_n_m2=[0.,3.,0.],
               intrinsic_couple_nm_per_m=[7.,4.,0.],distal_force_n=[12.,0.,-2.],
               distal_tip_moment_nm=[8.,0.,5.])
    rotation, displacement = tip_response(length,ei_y,ei_z,row,quadrature=quadrature)
    # Superposition of triangular lateral load, constant couple, tip force and tip moment.
    expected_ry = (2*length**2/2 + 4*length**2/2)/ei_y
    expected_rz = (3*length**4/8 + 5*length)/ei_z
    expected_y = (11*3*length**5/120 + 5*length**2/2)/ei_z
    expected_z = -(2*length**3/3 + 4*length**3/3)/ei_y
    np.testing.assert_allclose(rotation,[0.,expected_ry,expected_rz],rtol=2e-14)
    np.testing.assert_allclose(displacement,[0.,expected_y,expected_z],rtol=2e-14)


def test_frozen_controls_cover_all_development_cases():
    report = json.loads((ROOT/"embodiment-fixture-curvature-v1.json").read_bytes())
    cells = report["cases"]
    assert {(c["task_id"],c["role"],c["payload_kg"]) for c in cells} == {
        (t,r,p) for t in ("panel_rows-01","panel_rows-02") for r in ("baseline","candidate") for p in (.5,.55)}
    assert sum(c["sites"] for c in cells)==864
    assert sum(c["static_knots"] for c in cells)==104
    assert all(max(*c["quadrature_error_rad_m"],*c["gravity_control_error_rad_m"]) < 1e-14 for c in cells)
