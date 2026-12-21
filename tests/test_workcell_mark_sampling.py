import json

import numpy as np
import pytest

from scripts.workcell_diagonal_entry import ROOT
from scripts.workcell_mark_sampling import centroid, study


def test_integrated_spot_symmetry_and_missing_mark():
    for sigma in (.35,.68,1.36):
        np.testing.assert_allclose(centroid([0,0],sigma,0),[0,0])
        xy = np.array([.18,-.43])
        np.testing.assert_allclose(centroid(-xy,sigma,0),-centroid(xy,sigma,0))
    with pytest.raises(ValueError,match="not detected"):
        centroid([0,0],1,-255)


def test_registered_sampling_and_phase_errors():
    data = study()
    assert data == json.loads((ROOT/"workcell-mark-sampling-400.json").read_bytes())
    assert [r["pass_pairs"] for r in data["cases"]] == [68,46,256,237,256,256]
    for r in data["cases"]:
        assert r["phase_count"] == 256
        assert r["peak_error_um"] == pytest.approx(max(np.linalg.norm(r["worst_errors_um"],axis=1)))
        assert (r["peak_error_um"]<=data["tolerance_um"]) == (r["pass_pairs"]==256)
        assert r["pitch_um"]*r["width_px"] == data["field_um"]
