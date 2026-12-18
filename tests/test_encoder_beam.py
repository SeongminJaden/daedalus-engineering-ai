import numpy as np
import pytest

from scripts.encoder_beam import detector, PITCH_UM, SLOTS, phase_counts


@pytest.mark.parametrize("threshold", [.45,.5,.55])
def test_matches_direct_integration_including_seam(threshold):
    arcs = np.arange(SLOTS)[:,None]+np.array([0.,.5])
    arcs[1,1] = 1.265
    visible,missing = detector(arcs,180,threshold)
    assert missing == ([1] if threshold>=.5 else [])
    width = 180/PITCH_UM
    t = np.linspace(-.24,2.5,2301,endpoint=False)
    intervals = np.vstack([arcs[-1]-SLOTS,arcs[:3]])
    lengths = np.minimum(t[:,None]+width/2,intervals[:,1])-np.maximum(t[:,None]-width/2,intervals[:,0])
    direct = np.maximum(lengths,0).sum(axis=1)/width
    np.testing.assert_array_equal(np.searchsorted(visible.ravel(),t)%2,direct>=threshold)


def test_missing_pulse_and_wrap_at_high_rate():
    arcs = np.arange(SLOTS)[:,None]+np.array([0.,.5])
    arcs[1,1] = 1.265
    assert phase_counts(detector(arcs,180,.5)[0],128,8)=={"2044":8}
    assert phase_counts(detector(arcs,180,.45)[0],128,8)=={"2048":8}
    with pytest.raises(ValueError,match="jointly"):
        detector(arcs,300,.3)
