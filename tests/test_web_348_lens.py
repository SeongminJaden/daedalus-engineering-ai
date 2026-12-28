import numpy as np
import pytest
from scripts.web_348_lens import classify


def test_plate_isolation_and_mismatched_geometry():
    body = np.array([[-15,-12,1],[15,12,10]])
    a,b,c,d = [[-15,-12,1],[15,-12,1],[15,12,1],[-15,12,1]]
    lens = [[-8,0,0],[8,0,0],[0,8,0]]
    assert classify(np.array([lens]),body)["housing_triangles"] == 0
    case = classify(np.array([lens,[a,b,c],[a,c,d]]),body)
    assert case["remaining_xy_mm"] == [16,8] and case["housing_triangles"] == 2
    with pytest.raises(ValueError,match="rectangle"):
        classify(np.array([lens,[a,b,c],[a,b,d]]),body)
    with pytest.raises(ValueError,match="Mixed"):
        classify(np.array([lens,[a,b,lens[0]]]),body)
