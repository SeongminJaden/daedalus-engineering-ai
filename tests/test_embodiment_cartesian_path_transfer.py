import json
import math
from pathlib import Path
import pytest
from projects.manipulator import embodiment_cartesian_path_transfer as model


def test_frozen_archive_and_held_out_pair():
    file = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-path-transfer-v1.json"
    archive = json.loads(file.read_text())
    assert model.study()["content_sha256"] == archive.pop("content_sha256") == model._digest(archive)
    assert len({r["record_id"] for r in archive["records"]}) == 6
    held = [r for r in archive["records"] if r["split"]=="held_out"]
    assert len(held)==2 and held[0]["task_id"]==held[1]["task_id"]
    for r in held:
        arm = model._changed_forearm_length(model.build_arm(),r["forearm_delta_m"])
        assert r["retarget_path_passes"] and not r["copied_path_position_passes"]
        for x,point in zip(r["retarget"],r["target_base_m"]):
            residual = math.dist(model.forward_kinematics(arm,x["retarget_q_rad"]).tool_position(),point)
            assert residual == pytest.approx(x["retarget_error_m"])
            assert residual <= .001 and min(x["output_headroom_nm"]) >= 0


def test_unreachable_target_retained():
    rows = [r for r in model.study()["records"] if r["split"]=="negative_control"]
    assert len(rows)==2
    for r in rows:
        reachable,beyond = r["retarget"]
        assert reachable["success"] and not r["retarget_path_passes"]
        assert beyond["position_status"]=="outside_reach_bound" and not beyond["success"]
        assert r["copied_position_error_m"][-1] is None
