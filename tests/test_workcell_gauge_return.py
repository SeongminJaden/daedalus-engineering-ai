import pytest

from scripts import review_workcell_gauge_return as study

controls, review = study.controls, study.review


def test_registered_return_controls():
    cases = controls()["cases"]
    assert cases["source"]["status"] == cases["14"]["status"] == "no_surface_intrusion"
    assert cases["12"]["status"] == "surface_intrusion"
    assert cases["12"]["candidate"]["first_m"] == pytest.approx(.002005854111877)
    assert cases["12"]["candidate"]["last_m"] > cases["12"]["candidate"]["first_m"]
    assert len({r["candidate_sha256"] for r in cases.values()}) == 3


def test_invalid_inputs_are_not_passes(monkeypatch):
    monkeypatch.setattr(study, "MAX_BYTES", 8)
    with pytest.raises(ValueError, match="size limit"):
        review(bytes(9))
    with pytest.raises(ValueError, match="Invalid GLB"):
        review(b"bad")
