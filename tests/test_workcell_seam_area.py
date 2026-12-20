import json

import numpy as np
import pytest

from scripts.workcell_seam_area import ROOT, projected_cdf, study


def test_projected_area_special_cases():
    x = np.array([-2., -1., 0., 1., 2.])
    np.testing.assert_allclose(projected_cdf(x, 2, 2), [0, .125, .5, .875, 1])
    np.testing.assert_allclose(projected_cdf(x, 0, -4), [0, .25, .5, .75, 1])
    cdf = projected_cdf(x, -3, 1)
    np.testing.assert_allclose(cdf + cdf[::-1], 1)
    with pytest.raises(ValueError, match="extent"):
        projected_cdf(x, 0, 0)


def test_fixed_width_convergence():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-area-v1.json").read_bytes())
    assert sum(r["checks"][0]["false_positive"] for r in report["results"]) == 218
    for row in report["results"]:
        assert row["strip_detections"] == (0 if row["width_um"] == 1.5 else 128)
        checks = row["checks"]
        assert [x["side"] for x in checks if x["mesh_checked"]] == [4, 8, 16]
        assert all(c["false_positive"] == c["false_negative"] == 0 for c in checks[1:])
        assert np.all(np.diff([x["max_area_error"] for x in checks]) < 0)
        assert checks[-1]["max_area_error"] < .003
