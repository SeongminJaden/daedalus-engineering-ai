from pathlib import Path
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_independent_base_gravity as m


def test_archive_and_mass_closure():
    result=m.study()
    file=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-base-gravity-v1.json"
    assert result==json.loads(file.read_text())
    expected=2700*.15*2*.005*(.144140625-.15)
    for c in result["cases"]:
        assert c["base_mass_delta_kg"]==pytest.approx(expected)
        assert all(p["com_link_m"]==[.075,0.,0.] for p in c["base_properties"])
        for r in c["rows"]:
            np.testing.assert_allclose(r["holding_delta_nm"],0,atol=1e-14)
            assert max(abs(x) for x in r["holding_selected_nm"])>1.


def test_single_axis_inertia_change_matches_parallel_axis():
    for c in m.study()["cases"]:
        yaw_delta = c["centroid_tensor_delta_kg_m2"][1][1]+c["base_mass_delta_kg"]*.075**2
        assert yaw_delta<0
        expected=np.zeros((6,6))
        expected[0,0]=yaw_delta
        for r in c["rows"]:
            np.testing.assert_allclose(r["mass_matrix_delta_kg_m2"],expected,atol=1e-14,rtol=0)
