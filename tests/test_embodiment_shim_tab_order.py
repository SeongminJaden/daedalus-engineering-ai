import json
import pytest
from projects.manipulator import embodiment_shim_tab_order as study


def test_report_reproduces_without_training_or_second_plant():
    from unittest.mock import patch
    with patch.object(study.axis,"fit",side_effect=AssertionError), patch.object(study.axis.edge.prior.transfer,"replay",side_effect=AssertionError):
        report=study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_handoffs_and_reset_comparison():
    old=json.loads(study.parent.ARCHIVE.read_text())
    d=json.loads(study.ARCHIVE.read_text())
    assert d["both_orders_passing_walls"]==[]
    for c in d["cases"].values():
        assert set(c)=={"tab_a_then_tab_b","tab_b_then_tab_a"}
        for row in c.values():
            first=old["episodes"][row["first_episode_id"]]
            reset=old["episodes"][row["second_reset_control_id"]]
            assert row["second_start"]=={k:first["run"]["trace"][-1][k] for k in study.rail.STATE}
            assert row["second_outcome"]["request"]["goal_xyz"]==reset["request"]["goal_xyz"]
            assert row["second_outcome"]["request"]["tool_xyz"]!=reset["request"]["tool_xyz"]
            assert reset["status"]=="passed" and row["passed_sites"]==1
            assert row["second_outcome"]["decision"]["margin_m"]>0
            assert row["second_outcome"]["run"] is row["second_outcome"]["ik"] is None


def test_handoff_refuses_tampered_pass_and_blocks_failed_first_leg():
    assert study.handoff(dict(status="failed")) is None
    old=json.loads(study.parent.ARCHIVE.read_text())
    first=next(iter(old["episodes"].values()))
    first["run"]["trace_sha256"]="bad"
    with pytest.raises(ValueError,match="first-leg"):
        study.handoff(first)
