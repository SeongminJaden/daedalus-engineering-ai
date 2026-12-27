import numpy as np
import pytest

from scripts import audit_web_bushing_camera as camera
from scripts.audit_workcell_camera_sampling import audit
from scripts.review_web_high_detail_receipt import control_candidate
from scripts.check_complex_workcell_bore_resolution import PINS


def test_default_rays_and_bounded_phases():
    vertices = np.array([[-.01, -.01, 0.], [.01, .01, 0.], [0., .01, .01]])
    eye = np.array([0., -.12, 0.])
    center = np.array([0., 0., .005])
    default = list(camera.rays(vertices, eye, center))
    explicit = list(camera.rays(vertices, eye, center, 7, (.5, .5)))
    assert len(default) == len(explicit) == 49
    for (a, af), (b, bf) in zip(default, explicit, strict=True):
        assert np.array_equal(a, b) and af == bf
    for size, phase in ((22, (.5, .5)), (0, (.5, .5)), (7, (0., .5))):
        with pytest.raises(ValueError):
            list(camera.rays(vertices, eye, center, size, phase))


def test_shift_detected_across_grid_phases():
    _, candidate = control_candidate(True)
    report = audit(tuple(PINS)[1], candidate, "bushing-0-0", "axial", .001)
    rows = report["rows"]
    assert [r["depth_exceedances"] for r in rows] == [12, 14, 14, 56]
    assert rows[0]["worst"]["depth_error_mm"] == pytest.approx(.04400331944570679)
    assert rows[1]["worst"]["depth_error_mm"] > rows[0]["worst"]["depth_error_mm"]
    with pytest.raises(ValueError):
        audit(tuple(PINS)[1], candidate, "bushing-0-0", "axial", float("nan"))
