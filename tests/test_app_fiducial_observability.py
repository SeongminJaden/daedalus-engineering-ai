import json
from pathlib import Path

import numpy as np
import pytest

from scripts import screen_app_fiducial_observability as study

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_observability_reproduces_and_preserves_aperture_problem():
    r = study.audit()
    assert r == json.loads((ROOT / "app-fiducial-observability-v1.json").read_text())
    for row in r["rows"]["flat"]:
        assert row["rank"] == 0 and row["covariance_source_px2"] is None
    for row in r["rows"]["edge"]:
        assert row["rank"] == 1 and row["worst_std_source_px"] is None
    corner = r["rows"]["corner"]
    assert all(row["rank"] == 2 for row in corner)
    assert corner[-1]["worst_std_source_px"] > corner[0]["worst_std_source_px"]


def test_noise_scaling_and_invalid_inputs():
    image = study.patches()["corner"]
    a, b = study.measure(image, 2), study.measure(image, 2, 2*study.NOISE_STD)
    np.testing.assert_allclose(b["covariance_source_px2"], 4*np.array(a["covariance_source_px2"]))
    with pytest.raises(ValueError):
        study.measure(image, 2, 0)
    with pytest.raises(ValueError):
        study.area(image, 3)
