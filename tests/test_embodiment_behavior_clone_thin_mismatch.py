import json
import pytest
from projects.manipulator import embodiment_behavior_clone_thin_mismatch as m


def test_default_matched_trace_unchanged():
    assert m.access.study() == m.fb.dynamics.load(m.previous.SOURCE,m.previous.SOURCE_SHA)


def test_archived_models_and_hold_state():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-thin-mismatch-v1.json").read_text())
    m.fb.bc.verify(d)
    parent=m.fb.dynamics.load(m.previous.SOURCE,d["source_sha256"])
    assert d["controller_sha256"]==parent["sections"]["3"]["arm_sha256"]
    assert d["plant_sha256"]==parent["sections"]["2"]["arm_sha256"]!=d["controller_sha256"]
    assert d["matched_verification"]==parent["thin"]["verification"]
    assert d["plant_payload_kg"]==d["controller_payload_kg"]==.25
    row=d["stale"]
    arm=m.access.geometry(m.access.loaded.model.source.matched.inputs()[-2],parent["sections"])
    assert row["verification"]==m.access.tare.access.check_hold(arm,parent["goal_q_rad"],row)
    assert row["loaded"]["approach"]["trace"][0]==parent["thin"]["loaded"]["approach"]["trace"][0]
    assert row["loaded"]["approach"]["trace"][1]["position_norm_m"]!=pytest.approx(parent["thin"]["loaded"]["approach"]["trace"][1]["position_norm_m"],abs=1e-12)
    assert row["loaded"]["hold"]["termination"]=="budget_exhausted" and not row["verification"]["eligible"]
    assert row["verification"]["terminal_speed_m_s"] < .001
    assert row["verification"]["terminal_position_error_m"] > .0005
    assert "release_state" not in row["loaded"]
    for phase in ("approach","hold"):
        assert row["loaded"][phase]["clipped_updates"]==0
        assert row["loaded"][phase]["clearance"]["observed_sampled_pass"]
