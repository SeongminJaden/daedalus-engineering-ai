import json

import numpy as np
import pytest

from scripts.dowel_registration import ARCHIVE, fit_axis, study


def test_archived_gauges():
    report = study()
    expected = json.loads(ARCHIVE.with_name("dowel-registration-v1.json").read_text())
    for name, row in report["trials"].items():
        assert row["glb_sha256"] == expected["trials"][name]["glb_sha256"]
        assert row["pitch_mm"] == pytest.approx(60.08, abs=1e-6)
        for key in ("box_bias_um", "fitted_margin_um", "box_margin_um", "axes_mm"):
            np.testing.assert_allclose(row[key], expected["trials"][name][key], atol=1e-5)
    assert min(report["trials"]["fine"]["fitted_margin_um"]) > 9
    coarse = report["trials"]["coarse"]
    assert max(coarse["fitted_margin_um"]) < -46
    assert max(coarse["box_margin_um"]) < -55


def test_shifted_pin_duplicate_seam_and_tilt():
    theta = np.linspace(0, 2*np.pi, 21, endpoint=False)
    ring = np.column_stack((3+5*np.cos(theta), -2+5*np.sin(theta), np.ones_like(theta)))
    pin = np.vstack((ring, ring-[0, 0, 2], ring[:4]))
    np.testing.assert_allclose(fit_axis(pin), [3, -2, 0], atol=1e-10)
    pin[pin[:, 2] < 0, 0] += .03
    with pytest.raises(ValueError, match="Nonparallel"):
        fit_axis(pin)
    with pytest.raises(ValueError, match="Incomplete"):
        fit_axis(np.vstack((ring[:8], ring[:8]-[0, 0, 2])))
