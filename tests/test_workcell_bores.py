"""Controls for a fixed-axis probe through a polygonal annulus."""
import numpy as np
import pytest

from scripts.measure_workcell_bores import radius_mm


def test_bore_uses_edges_and_fixed_axis():
    t = np.arange(128) * np.pi / 64
    unit = np.column_stack((np.cos(t), np.sin(t)))
    ring = np.vstack((unit, unit[0]))
    profiles = [.010 * ring, .019 * ring]
    assert radius_mm(profiles, np.zeros(2)) == pytest.approx(10 * np.cos(np.pi / 128))
    assert radius_mm(profiles, np.array([.0001, 0])) == pytest.approx(9.9 * np.cos(np.pi / 128))
    assert radius_mm(profiles[:1], np.zeros(2)) is None
    assert radius_mm([profiles[0][:-1], profiles[1]], np.zeros(2)) is None
    assert radius_mm(profiles, np.array([.011, 0])) is None
