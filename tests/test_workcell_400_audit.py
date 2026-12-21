import pytest

from scripts.workcell_400_audit import ROOT, audit


def test_archive_only_provenance_and_late_contacts():
    result = audit()
    assert result["source"]["axis_source"] == "GLB"
    assert result["visual"]["axis_source"] == "archive"
    assert result["source"]["blocked"] == 0
    assert result["visual"]["blocked"] == 36
    assert [r["clear_then_blocked"] for r in result["visual"]["entry"]] == [36,35,17,0]


def test_refuse_source_substituted_for_visual():
    with pytest.raises(ValueError, match="Unexpected input"):
        audit(ROOT / "complex-workcell-001.glb")
