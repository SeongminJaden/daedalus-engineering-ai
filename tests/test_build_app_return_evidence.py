import pytest

from scripts.build_app_return_evidence import packet
from scripts.compare_app_color_target import source_bytes


def test_packet_retains_evidence_boundary():
    result = packet("color", source_bytes(), 0)
    assert result["measurement"]["status"] == "within_screen"
    assert result["tolerance_unit"] == "encoded_rgb_levels"
    assert result["service_provenance"] is result["credit_debit"] is None


def test_unknown_case_or_wrong_units_rejected():
    with pytest.raises(ValueError):
        packet("unknown", b"", 0)
    with pytest.raises(ValueError, match="integer"):
        packet("color", source_bytes(), .5)
