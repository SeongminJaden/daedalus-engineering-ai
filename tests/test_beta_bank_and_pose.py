import json
from pathlib import Path

import numpy as np
import pytest

from scripts import plan_web_bushing_bank as bank
from scripts import screen_app_stereo_gripper_pose as pose

BASE = Path("docs/physical_ai")


def test_bushing_bank_geometry_and_selection():
    report = bank.audit()
    assert report == json.loads((BASE / "web-bushing-bank-v1.json").read_text())
    assert report["selected_count"] == 12
    assert all(row["all_bores_pass"] for row in report["options"])
    assert report["options"][-1]["bytes"] < report["source_bytes"]
    source, _ = bank.choose.export.candidate()
    one = bank.build(source, 1)
    assert bank.choose.export.spacing.digest(one) == json.loads(
        (BASE / "web-bushing-pack-v1.json").read_text())["packed_sha256"]
    with pytest.raises(ValueError):
        bank.build(source, 2)


def test_gripper_pose_and_degenerate_fit():
    result = pose.audit()
    assert result == json.loads((BASE / "app-stereo-gripper-pose-v1.json").read_text())
    assert result["landmark_count"] == 9
    assert result["face_counts"]["bottom"]["all_three_visible"] == 0
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    rotation, shift = pose.rigid_fit(points, points+[.1, .2, .3])
    assert np.allclose(rotation, np.eye(3))
    assert np.allclose(shift, [.1, .2, .3])
    with pytest.raises(ValueError):
        pose.rigid_fit(np.zeros((3, 3)), np.zeros((3, 3)))


def test_bank_preserves_unrelated_scene_payloads():
    from scripts.prepare_animated_slide import parse
    source, _ = bank.choose.export.candidate()
    result = bank.build(source, 12)
    a, ab = parse(source)
    b, bb = parse(result)
    assert a["nodes"] == b["nodes"] and a["animations"] == b["animations"]
    changed_positions = set()
    target_meshes = set()
    for name in bank.NAMES[:12]:
        node, = [n for n in a["nodes"] if n.get("name") == name]
        target_meshes.add(node["mesh"])
        changed_positions.add(a["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"])
    for i, (x, y) in enumerate(zip(a["meshes"], b["meshes"], strict=True)):
        if i not in target_meshes:
            assert x == y
    def payload(doc, data, owner):
        view = doc["bufferViews"][owner["bufferView"]]
        offset = view.get("byteOffset", 0)
        return data[offset:offset+view["byteLength"]]
    for i, (x, y) in enumerate(zip(a["accessors"], b["accessors"][:len(a["accessors"])], strict=True)):
        if i not in changed_positions:
            assert {k: v for k, v in x.items() if k != "bufferView"} == {
                k: v for k, v in y.items() if k != "bufferView"}
            assert payload(a, ab, x) == payload(b, bb, y)


def test_bank_local_checks_bind_exact_candidate():
    report = json.loads((BASE / "web-bushing-bank-v1.json").read_text())
    candidate = report["options"][-1]["sha256"]
    checks = bank.local_checks(candidate, report["source_sha256"])
    assert checks["lost_visible_rays"] == 0
    assert checks["minimum_swept_lower_bound_mm"] > 0
    with pytest.raises(ValueError):
        bank.local_checks("wrong", report["source_sha256"])


def test_lifted_jaw_loses_stereo_landmarks():
    from scripts import audit_app_stereo_gripper_visibility as visibility
    result = visibility.controls()
    assert result == json.loads((BASE / "app-stereo-gripper-visibility-controls-v1.json").read_text())
    assert result["selected"]["counts"]["top"]["all_three_visible"] == 9
    assert result["lifted_jaw"]["counts"]["top"]["all_three_visible"] == 6
