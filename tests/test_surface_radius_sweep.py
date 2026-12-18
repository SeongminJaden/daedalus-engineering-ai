from copy import deepcopy

import numpy as np
import pytest

from scripts.surface_ball_probe import first_touch
from scripts.surface_radius_sweep import compare


def record(radius, source, returned):
    return dict(radius_mm=radius, grid=[1, 2], offset=[.37, .61], order="xy", cases={
        "source": dict(sha256="src", contact_tip_mm=source),
        "returned": dict(sha256="out", contact_tip_mm=returned)})


def test_difference_of_contact_changes():
    a = record(5, [1, 2], [1, 2])
    b = record(10, [1.01, 2.02], [1.013, 2.016])
    out = compare(a, b)["returned"]
    assert out["rms_change_um"] == pytest.approx(np.sqrt(12.5))
    assert out["max_abs_change_um"] == pytest.approx(4)
    with pytest.raises(ValueError, match="increase"):
        compare(b, a)


def test_registration_and_tip_failures():
    a = record(5, [1, 2], [1, 2])
    b = record(10, [1, 2], [1, 2])
    for field, value in (("offset", [0, 0]), ("order", "yx"), ("grid", [2, 1])):
        with pytest.raises(ValueError, match="registration"):
            compare(a, dict(b, **{field:value}))
    for values in ([1], [1, np.nan], [.999, 2]):
        bad = deepcopy(b)
        bad["cases"]["returned"]["contact_tip_mm"] = values
        with pytest.raises(ValueError):
            compare(a, bad)
    b["cases"]["source"]["sha256"] = "other"
    with pytest.raises(ValueError, match="digest"):
        compare(a, b)


def test_ball_lift_on_inclined_face_is_linear_in_radius():
    plane = np.array([[[-1., -1., -.125], [1., -1., .125], [0., 1., 0.]]])
    for radius in (.005, .01, .02):
        tip = first_touch(plane, [0, 0], radius)-radius
        assert tip == pytest.approx(radius*(np.sqrt(1+.125**2)-1), abs=1e-12)
