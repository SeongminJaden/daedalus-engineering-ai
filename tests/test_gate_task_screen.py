import pytest

from scripts import screen_gate_task_return as screen
from scripts.prepare_workcell_gate_transfer import build


@pytest.fixture(scope="module")
def controls():
    return screen.controls()


def test_distinct_failure_mechanisms(controls):
    assert controls["identity"]["status"] == "screen_passed"
    delayed = controls["delayed"]
    assert delayed["status"] == "screen_failed"
    assert set(delayed["blockers"]) == {"sampled_gate_overlap", "raised_view_new_occlusion"}
    assert delayed["clearance"]["overlapping"] == 13
    damaged = controls["open_gate"]
    assert set(damaged["blockers"]) == {"station_topology", "sampled_station_surface"}
    assert damaged["topology"]["changed"] == ["transfer-gate"]
    dented = controls["dented_gate"]
    assert dented["blockers"] == ["sampled_station_surface"]
    assert dented["topology"]["changed"] == []
    assert dented["surface"]["changed"] == ["transfer-gate"]
    assert dented["surface"]["max_sampled_mm"] > 3


def test_binding_fails_before_measurement(monkeypatch):
    monkeypatch.setattr(screen, "measure", lambda _: pytest.fail("Unbound measurement"))
    with pytest.raises(ValueError, match="receipt"):
        screen.review_web({}, build("synchronized"))
    r = screen.review_app({}, dict(track="APP", cloud_receipt_sha256="wrong"), b"{}", b"", "unused")
    assert r["status"] == "review_required" and r["measurement"] is None


def test_invalid_glb_is_unresolved():
    result = screen.measure(b"not a GLB")
    assert result["status"] == "unresolved"
    assert result["blockers"] == ["unsupported_motion_or_view"]
