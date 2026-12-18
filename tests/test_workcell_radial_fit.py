import json

import numpy as np
import pytest

from scripts.workcell_radial_fit import CHECK, ORIGIN, RADIUS, ROOT, WITNESS, project, recover, study


def test_inverse_and_ambiguous_marker():
    rng = np.random.default_rng(72)
    points = ORIGIN+rng.uniform(-.6,.6,size=(100,2))*RADIUS
    for amplitude in (-40.,0.,40.):
        fitted = project(CHECK, amplitude, 0.)
        np.testing.assert_allclose(recover(project(points, amplitude, 0.), fitted),points,atol=1e-13,rtol=0)
        np.testing.assert_array_equal(fitted, project(CHECK, amplitude, 100.))
        assert np.linalg.norm(recover(project(WITNESS, amplitude, 100.),fitted)-WITNESS) > 23e-6
    with pytest.raises(ValueError):
        recover(points, CHECK+[.001,0.])


def test_identity_control_detects_mismatch_without_export():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert report["source"] == report["visual"]
    assert [s["clear"] for s in report["source"]] == [40,40,38,38]


def test_pair_identities_against_radial_control():
    report = json.loads((ROOT/"workcell-radial-fit-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-radial-v1.json").read_bytes())
    assert report["visual_sha256"] == prior["visual_sha256"]
    assert report["targets"] == prior["targets"]
    for name in ("source","visual"):
        for row in report[name]:
            assert row["calibration_error_um"] < 1e-8
            assert row["clear"] == prior[name][0]["clear"]-len(row["lost"])+len(row["gained"])
            if row["extra_coefficient_um"] == 0:
                assert row["maximum_gap_change_um"] < 1e-8
                assert not row["lost"] and not row["gained"]
