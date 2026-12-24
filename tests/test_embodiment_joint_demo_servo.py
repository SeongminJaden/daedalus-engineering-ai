import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from core.assembly import forward_kinematics

from projects.manipulator import embodiment_joint_demo_servo as sim


def ingest(doc, p):
    raw = json.dumps(doc, sort_keys=True, indent=2).encode()
    p.write_bytes(raw)
    return sim.evaluate(p, hashlib.sha256(raw).hexdigest(), "development")


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    return sim.study(ingest(sim.fixture(), tmp_path_factory.mktemp("servo") / "source.json"))


def test_common_goals_and_achieved_state(result):
    assert result["lineage"]["source_sha256"] == "0950be313186c094d700e45c4a2c70df759e237729661acf8507c63b168d2a7b"
    cases = result["cases"]
    for case, change, passes in zip(cases, [-.02, 0., .02], [0, 2, 0], strict=True):
        model = sim._changed_forearm_length(sim.build_arm(), change)
        assert sim._digest(model.model_dump(mode="json")) == case["design_sha256"]
        assert case["summary"]["goal_passes"] == passes
        for record, ref in zip(case["records"], cases[1]["records"], strict=True):
            assert (record["pair_id"], record["goal_m"]) == (ref["pair_id"], ref["goal_m"])
            if record["status"] == "sampled":
                xyz = forward_kinematics(model, record["result"]["q_rad"]).tool_position()
                assert record["result"]["task_error_m"] == pytest.approx(np.linalg.norm(xyz-record["goal_m"]))
        assert case["records"][-1]["rejected_joints"] == ["j3_elbow"]
        assert case["records"][-1]["result"] is None


def test_torque_beam_and_terminal_clock(result):
    for case in result["cases"]:
        rows = [r["result"] for r in case["records"][:4]]
        assert rows[-1]["command"] is None and rows[-1]["beam_command_right"] is None
        assert len(rows) == 4 and case["summary"]["held_commands"] == 3
        assert case["summary"]["clipped_commands"] == 0 and case["plant_stop"] is None
        for r in rows[:-1]:
            demand = r["beam_command_right"]
            assert 0 <= demand["elbow_projection_error_nm"] < 1e-8
            assert demand["peak_stress_pa"] > 0 and demand["tip_displacement_m"] > 0
            np.testing.assert_allclose(r["command"]["applied_nm"], np.clip(r["command"]["requested_nm"], -10, 10))
        assert case["summary"]["structural_qualification"] is None


def test_permission_gate_and_rejected_source(tmp_path, monkeypatch):
    def forbidden(*args):
        pytest.fail("Plant called on ineligible input")
    monkeypatch.setattr(sim.feedback, "run", forbidden)
    p = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-joint-demo-fixture-v1.json"
    old = sim.evaluate(p, hashlib.sha256(p.read_bytes()).hexdigest(), "development")
    assert sim.study(old)["reason"] == "Simulation permission absent"
    assert sim.study(sim.evaluate(p, "bad", "development"))["status"] == "unassessed"
    doc = sim.fixture()
    doc["samples"][0]["t"] = .01
    del doc["content_sha256"]
    doc["content_sha256"] = sim._digest(doc)
    assert "uniform" in sim.study(ingest(doc, tmp_path / "other.json"))["reason"]
