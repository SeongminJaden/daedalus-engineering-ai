import numpy as np
import pytest

from scripts.compare_complex_bore_eccentricity import gap


def test_square_section_offset_and_outside():
    points = np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float)
    edges = np.stack((points,np.roll(points,-1,axis=0)),axis=1)
    assert gap(edges,[0,0],.5)==pytest.approx(500000)
    assert gap(edges,[.6,0],.5)==pytest.approx(-100000)
    assert gap(edges,[2,0],.5) is None


def test_degenerate_section_rejected():
    with pytest.raises(ValueError):
        gap(np.zeros((1,2,2)),[0,0])


def test_registered_sources_change_the_18_um_fit_decision():
    from scripts.compare_complex_bore_eccentricity import audit
    old, fine = audit()["cases"]
    old18 = next(r for r in old["summary"] if r["offset_um"]==18)
    fine18 = next(r for r in fine["summary"] if r["offset_um"]==18)
    assert old18["samples"]==fine18["samples"]==288
    assert old18["nonpositive"]==288 and fine18["nonpositive"]==0
    assert old18["maximum_um"] < 0 < fine18["minimum_um"]
