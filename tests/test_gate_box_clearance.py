import math

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from scripts import measure_gate_box_clearance as clearance


def box(center, angle=0):
    return (np.array(center,dtype=float), np.ones(3),
            Rotation.from_euler("y",angle,degrees=True).as_matrix(), np.zeros(3))


def test_analytic_distances_and_rotation():
    a = box([0,0,0])
    assert clearance.distance(a,box([1,1,1])) == 0
    assert clearance.distance(a,box([3,0,3])) == pytest.approx(math.sqrt(2))
    assert clearance.distance(a,box([3,3,3])) == pytest.approx(math.sqrt(3))
    assert clearance.distance(a,box([3,0,0],45)) == pytest.approx(2-math.sqrt(2))


def test_pinned_controls_and_receipt_binding():
    r = clearance.controls()
    assert r["identity"]["minimum_output_mm"] == pytest.approx(92,abs=.001)
    assert r["identity"]["max_distance_change_mm"] == 0
    assert r["delayed"]["zero_distance_samples"] == 13
    assert r["detached"]["max_distance_change_mm"] == pytest.approx(30,abs=.001)
    with pytest.raises(ValueError,match="receipt"):
        clearance.review_web({},clearance.gate.source_blob())
