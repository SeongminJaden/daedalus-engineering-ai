import json
import math

import numpy as np
import pytest

from scripts.workcell_ring_center import ROOT
from scripts.workcell_third_mark import LIMIT, mismatch, study


def test_similarity_invariance_and_sharp_error_bound():
    p = np.array([[[-70000.,0.],[70000.,0.],[0.,-70000.]]])
    np.testing.assert_allclose(mismatch(p@[[0,2],[-2,0]]+[50,60]),0)
    delta = 5/math.sqrt(2)
    errors = np.array([[delta,-delta],[delta,delta],[-5,0]])
    assert mismatch(p+errors)[0] == pytest.approx(LIMIT)
    p[0,1,0] += 20
    assert mismatch(p)[0] == pytest.approx(20/math.sqrt(2))


def test_replay_rejects_contacts_and_some_clear_commands():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-third-mark-400.json").read_bytes())
    assert len(doc["cases"]) == 10
    for row in doc["cases"]:
        assert row["accepted_contacts"] == 0
        if row["case"]=="scale_only":
            assert row["rejected_phases"] == 0
        elif row["case"]=="right_small":
            assert row["contacts"] == 0 and 0 < row["rejected_phases"] < doc["phase_count"]
        else:
            assert row["rejected_phases"] == doc["phase_count"] and row["contacts"] > 0
