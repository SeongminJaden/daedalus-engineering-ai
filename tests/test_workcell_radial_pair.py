import json
from itertools import product

import numpy as np
import pytest

from scripts.workcell_radial_pair import CHECK, ROOT, WITNESS, fit, invert, project, study


def test_exact_coefficient_recovery_and_degenerate_radii():
    markers = np.stack((CHECK, WITNESS))
    coeffs = fit(markers, project(markers,-40.,75.))
    np.testing.assert_allclose(coeffs, [-40.,75.], atol=1e-8)
    with pytest.raises(ValueError):
        fit(markers[[0,0]], markers)
    points = np.array([[0.,-.62],[.88,-.7]])
    np.testing.assert_allclose(invert(project(points,*coeffs), coeffs), points, atol=1e-13, rtol=0)


def test_offline_identity_and_noise_grid():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    for radius in (.62,.85):
        rows = [r for r in report["cases"] if abs(r["second_radius"]-radius)<1e-10]
        assert {r["errors_um"] for r in rows} == set(product((-5.,0.,5.),repeat=2))
        assert all(r["source"]==r["visual"] for r in rows)
        assert min(r["source"]["clear"] for r in rows) == (7 if radius==.62 else 40)


def test_clean_export_recovers_signed_gap_roster():
    data = json.loads((ROOT/"workcell-radial-pair-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-radial-fit-v1.json").read_bytes())
    assert data["visual_sha256"] == prior["visual_sha256"] and data["targets"] == prior["targets"]
    clean = [c for c in data["cases"] if not any(c["errors_um"])]
    assert len(clean) == 2
    for r in clean:
        assert r["validation_error_um"] < 1e-8
        for k in ("source","visual"):
            assert r[k]["maximum_gap_change_um"] < 1e-8 and not r[k]["gained"] and not r[k]["lost"]
