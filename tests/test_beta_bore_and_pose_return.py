import json
from pathlib import Path

import pytest

from scripts import audit_app_gripper_pose_return as pose
from scripts import audit_web_bushing_bore as bore
from scripts import export_web_channel_candidate as web

DOCS = Path("docs/physical_ai")


def test_bore_control_preserves_topology_but_loses_fit():
    result = bore.controls()
    assert result == json.loads((DOCS / "web-bushing-bore-controls-v1.json").read_text())
    good, bad = result["identity"], result["radial_shrink"]
    assert good["status"] == "within_screen"
    assert good["minimum_sampled_clearance_mm"] == pytest.approx(.25, abs=.001)
    assert bad["status"] == "outside_screen"
    assert bad["reference_topology"] == bad["supplied_topology"]
    assert bad["minimum_sampled_clearance_mm"] == pytest.approx(-.25, abs=.001)


def test_pose_return_detects_lost_poses():
    result = pose.controls()
    assert result == json.loads((DOCS / "app-gripper-pose-return-controls-v1.json").read_text())
    assert not result["identity"]["lost_poses"]
    assert len(result["inward_jaw"]["lost_poses"]) == 9
    assert pose.audit(web.candidate()[0])["status"] == "unresolved"
