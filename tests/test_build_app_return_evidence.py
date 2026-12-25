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


@pytest.mark.parametrize("case", ["color", "stress-base", "stress-mesh", "stress-texture", "stress-combined"])
def test_cli_rgb_tolerance_matches_comparator_contract(case):
    from scripts.build_app_return_evidence import cli_tolerance
    value = cli_tolerance(case, 2.0)
    assert type(value) is int and value == 2
    with pytest.raises(ValueError, match="integer"):
        cli_tolerance(case, 2.5)


def test_section_tolerance_preserves_fraction():
    from scripts.build_app_return_evidence import cli_tolerance
    assert cli_tolerance("louver", .25) == .25


def test_stress_registration_is_optional_and_source_bound(monkeypatch):
    from scripts.build_app_return_evidence import CASES
    from scripts.audit_app_stress_texture import reference, digest

    blob = reference("surface-128-512.glb")
    sha = digest(blob)
    monkeypatch.setitem(CASES, "stress-base",
                        (lambda blob, tol: dict(source_sha256=sha, supplied_sha256=sha), "encoded_rgb_levels"))
    result = packet("stress-base", blob, 2, texture_registration=True)
    assert result["texture_registration"]["max_rgb_error"] == 0
    monkeypatch.setattr("scripts.audit_app_spatial_texture.compare",
                        lambda *args:dict(source_sha256="a"*64, supplied_sha256=sha))
    with pytest.raises(ValueError, match="does not match"):
        packet("stress-base", blob, 2, texture_registration=True)
    with pytest.raises(ValueError, match="stress case"):
        packet("color", blob, 2, texture_registration=True)
