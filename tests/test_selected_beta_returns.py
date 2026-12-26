import json
from pathlib import Path

from scripts import audit_app_selected_gripper as app
from scripts import audit_web_packed_workcell as web

BASE = Path("docs/physical_ai")


def test_selected_app_controls():
    result = app.controls()
    assert result == json.loads((BASE / "app-selected-gripper-controls-v1.json").read_text())
    assert result["identity"]["status"] == "within_screen"
    assert len(result["inward_jaw"]["lost_poses"]) == 9
    assert result["inward_jaw"]["status"] == "review"


def test_packed_web_controls_and_bore_failure(monkeypatch):
    archived = json.loads((BASE / "web-packed-workcell-controls-v1.json").read_text())
    blob = web.reference()
    center = web.bore.mesh(blob).bounds.mean(axis=0)
    # The full-scene identity and shrink runs are archived. Isolate the bore
    # failure here to keep this regression independent of scene raster cost.
    def scene_screen(_):
        return dict(status="measured", motion={"pin": dict(status="within_screen")},
                    topology=dict(missing_nodes=[], added_nodes=[], changed_nodes=[]),
                    clearance_screen=dict(status="within_screen"),
                    camera=dict(status="measured", lost_ready_times_s=[]))
    monkeypatch.setattr(web.channel, "audit", scene_screen)
    identity = web.audit(blob)
    shrink = web.audit(web.bore.shrunken_control(blob, center))
    assert identity == archived["identity"]
    assert shrink == archived["radial_shrink"]
    assert shrink["reasons"] == ["bore"]
