import pytest

from scripts.review_app_factorial_repeats import audit, controls


def test_repeat_controls_preserve_spans_and_missing():
    result = controls()
    ranges = result["complete"]["observed_ranges"]
    assert ranges["interaction_mib"] == dict(min_mib=25., max_mib=30., span_mib=5.)
    assert result["incomplete"]["observed_ranges"] is None
    assert result["incomplete"]["incomplete_blocks"] == ["synthetic-1"]


def test_duplicate_block_rejected():
    with pytest.raises(ValueError, match="block IDs"):
        audit([dict(block_id="a",records=[]), dict(block_id="a",records=[])])
