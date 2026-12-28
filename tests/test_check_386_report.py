import numpy as np
import pytest

from scripts.check_386_report import bound


def test_directional_surface_lower_bound():
    source = np.array([[0,0,0],[3,4,12]], dtype=float)
    assert bound(source, source)["lower_bound_pct"] == 0
    assert bound(source, source*.5)["lower_bound_pct"] == 0
    assert bound(source, source-[0,0,.13])["lower_bound_pct"] == pytest.approx(1.)
    assert bound(source, source+[.13,0,0])["lower_bound_pct"] == pytest.approx(1.)
