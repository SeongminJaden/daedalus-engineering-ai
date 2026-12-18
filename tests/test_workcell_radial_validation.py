import json

import numpy as np
import pytest

from scripts import workcell_radial_pair as radial


def test_check_marker_does_not_enter_fit(monkeypatch):
    raw = (radial.ROOT/"complex-workcell-001.glb").read_bytes()
    original = radial.study(raw, candidate=True, challenge=True)
    monkeypatch.setattr(radial,"VALIDATION",radial.ORIGIN+[.35*radial.RADIUS,0.])
    changed = radial.study(raw, candidate=True, challenge=True)
    for a,b in zip(original["cases"],changed["cases"],strict=True):
        assert a["coefficients_um"] == b["coefficients_um"]
        assert a["source"] == a["visual"] == b["visual"]
        assert a["validation_residuals_um"] != b["validation_residuals_um"]


def test_signed_residuals_reconstruct_noisy_readings():
    r = json.loads((radial.ROOT/"workcell-radial-validation-v1.json").read_bytes())
    assert len(r["cases"]) == 18
    for row in r["cases"]:
        values=np.array(row["validation_residuals_um"])
        assert abs(values[1]) == pytest.approx(row["validation_error_um"])
        corrected=radial.VALIDATION+np.column_stack((values,np.zeros(3)))*1e-6
        readings=radial.project(corrected,*row["coefficients_um"])
        noise=(readings-radial.alternate(radial.VALIDATION))*1e6
        np.testing.assert_allclose(noise[:,0],r["validation_noise_um"],atol=1e-8)
        np.testing.assert_allclose(noise[:,1],0,atol=1e-8)


def test_unmodelled_term_can_reverse_spacing_order():
    r=json.loads((radial.ROOT/"workcell-radial-validation-v1.json").read_bytes())
    narrow,wide=sorted(({x["second_radius"] for x in r["cases"]}))
    for radius,expected in [(narrow,3),(wide,38)]:
        rows=[x for x in r["cases"] if x["second_radius"]==radius]
        assert min(x["source"]["clear"] for x in rows)==expected
    clean=sorted((x for x in r["cases"] if not any(x["errors_um"])),key=lambda x:x["second_radius"])
    assert clean[0]["validation_error_um"] < clean[1]["validation_error_um"]
