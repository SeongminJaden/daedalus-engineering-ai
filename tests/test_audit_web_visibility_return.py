import numpy as np
import pytest

from scripts.audit_web_visibility_return import classify, compare
from scripts.prepare_complex_workcell_motion import build


def test_ray_classification_with_blocker():
    target = np.array([[[-1., -1., 2.], [1., -1., 2.], [0., 1., 2.]]])
    blocker = target.copy()
    blocker[:, :, 2] = 1
    vertices = target.reshape(-1, 3)
    pins = {"pin": (vertices, target)}
    eye, ray = np.zeros(3), np.array([0., 0., 1.])
    assert classify((np.empty((0, 3, 3)), pins), "pin", eye, ray) == "visible"
    assert classify((blocker, pins), "pin", eye, ray) == "occluded"
    assert classify((blocker, pins), "pin", eye, np.array([1., 0., 0.])) == "target_miss"


def test_fixed_source_rays_detect_frozen_motion():
    source, frozen = build()
    same = compare(source, views=("elevated",), times=(.5,))
    assert same["status"] == "measured"
    for row in same["rows"]:
        assert sum(row["transitions"].values()) == 25
        assert all(k.split("_to_")[0] == k.split("_to_")[1] for k in row["transitions"])
    stopped = compare(frozen, views=("elevated",), times=(.5,))
    assert any("visible_to_target_miss" in r["transitions"] for r in stopped["rows"])


def test_invalid_view_rejected():
    with pytest.raises(ValueError):
        compare(b"", views=("unknown",))
