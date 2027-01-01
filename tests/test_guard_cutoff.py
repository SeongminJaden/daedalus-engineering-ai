import numpy as np
import pytest

from scripts.check_guard_cutoff import readout, source, verify_samples


def test_zero_cutoff_keeps_all_four_bands():
    assert readout(source()) == {'unit': '0011', 'scaled': '1111'}


def test_only_zero_alpha_band_recovers():
    blue, orange = [65, 118, 175], [243, 124, 51]
    control = np.array([[blue, blue, orange, orange], [orange] * 4], dtype=np.uint8)
    delivery = control.copy()
    delivery[1, 0] = 42
    verify_samples(delivery, control)
    with pytest.raises(ValueError, match='Only'):
        verify_samples(delivery, delivery)
    control[0, 0] = orange
    with pytest.raises(ValueError, match='Only'):
        verify_samples(delivery, control)
    delivery[0, 0] = orange
    with pytest.raises(ValueError, match='blue'):
        verify_samples(delivery, control)
