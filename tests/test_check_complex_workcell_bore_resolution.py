import json
import numpy as np
import pytest

from scripts.check_complex_workcell_bore_resolution import audit, bore_radius


def ring(offset=0):
    a = np.arange(32) * 2 * np.pi / 32
    points = np.c_[.01*np.cos(a)+offset, np.zeros(32), .01*np.sin(a)]
    return np.stack([points, np.roll(points, -1, axis=0)], axis=1)


def test_closed_centered_section_and_missing_segment():
    assert bore_radius(ring(), np.zeros(2)) == pytest.approx(.01*np.cos(np.pi/32))
    with pytest.raises(ValueError, match="Open"):
        bore_radius(ring()[:-1], np.zeros(2))
    with pytest.raises(ValueError, match="Disconnected|branched"):
        bore_radius(np.concatenate([ring(), ring(.00005)]), np.zeros(2))


def test_registered_sources_have_paired_roster_and_different_clearance():
    report = audit()
    a, b = [c["bushings"] for c in report["cases"]]
    assert len(a) == len(b) == 36
    assert [r["name"] for r in a] == [r["name"] for r in b]
    assert all(16.9 < r["radial_clearance_um"] < 17 for r in a)
    assert all(19.7 < r["radial_clearance_um"] < 19.9 for r in b)
    assert all(y["radial_clearance_um"] > x["radial_clearance_um"] for x,y in zip(a,b))
