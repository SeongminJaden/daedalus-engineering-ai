import pytest

from scripts.sweep_beta_assembly_task import stepped_values


def test_stepped_values_includes_both_forward_endpoints():
    assert stepped_values(-60, 0, 2) == list(range(-60, 1, 2))


def test_stepped_values_includes_both_reverse_endpoints():
    assert stepped_values(4, 0, 1) == [4, 3, 2, 1, 0]


def test_stepped_values_rejects_non_dividing_step():
    with pytest.raises(ValueError, match="divide the path length"):
        stepped_values(0, 1, 0.3)


def test_stepped_values_rejects_nonpositive_step():
    with pytest.raises(ValueError, match="step must be positive"):
        stepped_values(0, 1, 0)
