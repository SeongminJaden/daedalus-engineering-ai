import json

import numpy as np
import pytest

from scripts import workcell_pin_tilt as model


def test_fourth_corner_excluded():
    design = model.design(model.vertical.XZ)
    slopes = np.array([[20.,-10.,5.],[-10.,5.,1.],[0.,0.,0.]])
    observations = 740+slopes@design.T
    observations[:,3] += 9
    fit = model.calibrate(observations)
    np.testing.assert_allclose(fit["plane"],slopes,atol=1e-10)
    np.testing.assert_allclose(observations[:,3]-740-fit["plane"]@design[3],9)
    observations[0,3] = np.nan
    with pytest.raises(ValueError):
        model.calibrate(observations)


def test_plane_replay():
    root = model.prior.ROOT
    data = json.loads((root/"workcell-pin-tilt-v1.json").read_bytes())
    assert model.study()==data
    ref = json.loads((root/"workcell-pin-vertical-v1.json").read_bytes())
    assert len(data["cases"])==9
    for row in data["cases"]:
        np.testing.assert_allclose(row["plane"]["check_mm"],0,atol=1e-10)
        for k,v in ref["cases"][15]["registered"].items():
            assert row["plane"][k]==v
    assert sum(row["median"]["failed_layouts"]>0 for row in data["cases"])==7
