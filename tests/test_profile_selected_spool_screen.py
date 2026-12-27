import pytest

from scripts.profile_selected_spool_screen import peak_bytes


def test_peak_rss_units():
    assert peak_bytes(2048, "darwin") == 2048
    assert peak_bytes(2048, "linux") == 2097152
    with pytest.raises(ValueError):
        peak_bytes(2048, "unknown")
