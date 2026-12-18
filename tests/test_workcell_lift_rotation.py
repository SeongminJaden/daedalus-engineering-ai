import numpy as np
import pytest

from scripts.workcell_lift_rotation import interval, support


def test_interior_extremum_and_direction():
    point = np.array([[3., -4.]])
    assert interval(point, 90) == pytest.approx((3., 5.))
    assert interval(point, -90) == pytest.approx((-4., 3.))
    assert interval(point, 0) == (3., 3.)
    assert interval(point, -360) == (-5., 5.)
    with pytest.raises(ValueError):
        support(point, 361)


@pytest.mark.parametrize("degrees", [5, -15, 90, -300])
def test_support_agrees_with_dense_rotations(degrees):
    points = np.array([[19., -2.], [-16., 12.], [3., 18.], [-4., -19.]])
    angles = np.linspace(0, np.deg2rad(degrees), 50001)
    x = points @ np.array([np.cos(angles), -np.sin(angles)])
    np.testing.assert_allclose(interval(points, degrees), [x.min(), x.max()], atol=5e-8, rtol=0)
