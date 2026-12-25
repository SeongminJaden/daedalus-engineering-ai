import numpy as np
import pytest

from scripts.audit_app_rigid_registration import audit, fit, transform


def test_registration_keeps_metric_scale_visible():
    result = audit()
    assert result["rigid"]["heldout_max_mm"] > 1
    assert result["similarity"]["heldout_max_mm"] < 1e-9
    assert result["similarity"]["scale"] == pytest.approx(1/1.1)
    assert np.linalg.det(result["rigid"]["rotation"]) == pytest.approx(1)


def test_reject_collinear_and_do_not_fit_reflection():
    line = np.array([[0., 0, 0], [1, 0, 0], [2, 0, 0]])
    with pytest.raises(ValueError):
        fit(line, line)
    points = np.array([[0., 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    reflected = points * [-1, 1, 1]
    model = fit(points, reflected)
    assert np.linalg.det(model[0]) == pytest.approx(1)
    assert np.linalg.norm(transform(points, model)-reflected) > .1
