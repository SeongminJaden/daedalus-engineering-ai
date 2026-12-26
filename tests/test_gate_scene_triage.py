import pytest

from scripts import triage_gate_scene_return as triage


def test_registered_triage_controls():
    controls = triage.controls()["controls"]
    expected = dict(identity="screen_passed", subdivided_tag="remesh_review",
                    blank_tag="appearance_review", shifted_uv="appearance_review",
                    detached_hinge="hinge_review", shifted_plate="geometry_review",
                    delayed_gate="task_review")
    assert {k:v["status"] for k,v in controls.items()} == expected
    assert all(not v["automatic_approval"] for v in controls.values())
    assert controls["subdivided_tag"]["tag_surface"]["passes"]
    assert not controls["subdivided_tag"]["strict_preflight_passed"]


def test_unbound_and_unsupported_returns_do_not_pass(monkeypatch):
    source = triage.gate.source_blob()
    with pytest.raises(ValueError, match="receipt"):
        triage.review_web({},source)
    monkeypatch.setattr(triage,"measure",lambda _:pytest.fail("Unbound measurement"))
    result = triage.review_app({},dict(track="APP",cloud_receipt_sha256="wrong"),b"{}",source,"unused")
    assert result["status"] == "review_required" and result["measurement"] is None
