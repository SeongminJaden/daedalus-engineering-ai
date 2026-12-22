import math
import numpy as np
import pytest
from projects.manipulator import embodiment_encoder_pose_readback as reader


def test_signed_ties_grid_and_invalid_inputs():
    step=math.tau/8
    np.testing.assert_array_equal(reader.decode(step*np.array([-.5,-1.5,.5,1.5]),3),step*np.array([0,-2,0,2]))
    for bits in (True,0,33,1.5):
        with pytest.raises(ValueError):
            reader.decode([0],bits)
    with pytest.raises(ValueError):
        reader.decode([math.nan],12)


def test_readback_on_frozen_routes_and_high_precision_limit():
    sample=lambda bits:[s for c in reader.study(bits)["cases"] for s in c["samples"]]
    coarse,fine=sample(12),sample(32)
    assert len(coarse)==len(fine)==32
    assert all(s["actual_pass"] for s in coarse)
    assert max(s["readback_displacement_m"] for s in fine)<1e-8
    assert max(s["readback_displacement_m"] for s in coarse)>1e-4
