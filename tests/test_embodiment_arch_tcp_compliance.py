import numpy as np
import pytest
from projects.manipulator import embodiment_arch_tcp_compliance as m


def test_straight_tip_compliance_and_rigid_rotation_covariance():
    _, arm = m.archive.origin.prior.arms()
    link = arm.link("forearm")
    props = link.genome.section_properties()
    length = link.length_m
    e = m.get_material(link.genome.material_id).youngs_modulus_pa
    expected = np.diag([length/(e*props.area_m2), length**3/(3*e*props.i_x_m4), length**3/(3*e*props.i_y_m4)])
    root = np.eye(4)
    tip = np.array([length, 0., 0.])
    np.testing.assert_allclose(m.compliance(link, root, tip), expected, atol=1e-18)
    root[:3,:3] = np.roll(np.eye(3), 1, axis=0)
    root[:3,3] = [.1, .2, -.04]
    rot = root[:3,:3]
    np.testing.assert_allclose(m.compliance(link, root, root[:3,3]+rot@tip), rot@expected@rot.T, atol=1e-18)


def test_arch_worst_axis_and_optional_budget():
    rows = m.study(displacement_cap_m=0.)["samples"]
    assert len(rows) == 16
    for row in rows:
        r = row["response"]
        assert not r["within_cap"] and min(r["principal_m_per_n"]) > 0
        axis = r["worst_force_axis_base"]
        assert np.linalg.norm(axis) == pytest.approx(1.)
        np.testing.assert_allclose(np.array(r["matrix_base_m_per_n"]) @ axis,
                                   np.array(axis)*r["max_displacement_m"], atol=1e-18)
    with pytest.raises(ValueError):
        m.study(force_n=-1)
