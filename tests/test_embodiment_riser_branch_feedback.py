import json
import pytest

from projects.manipulator import embodiment_riser_branch_feedback as model


def test_raw_adapter_retains_all_prescribed_knots_and_slopes():
    s=model.runner.fixture.load(model.loads.PARENT,model.loads.PARENT_SHA)
    c=model.raw_command(s)
    assert [r["q_rad"] for r in c["command_ik"]]==s["q_rad"]
    assert c["rates_rad_s"]==s["rates_rad_s"] and c["times_s"]==s["times_s"]
    with pytest.raises(ValueError,match="raw"):
        model.raw_command(dict(s,branch=[3,6]))


def test_archived_replay_independent_verdict():
    d=json.loads((model.runner.fixture.ROOT/"embodiment-riser-branch-feedback-v1.json").read_bytes())
    t=d["trial"]
    run=t["run"]
    limits=d["limits"]
    assert t["sample_count"]==768 and run["updates"]==384 and run["status"]=="completed"
    assert run["at_2s"]["time_s"]==2. and run["at_4s"]["time_s"]==4.
    assert d["minimum_substep_start_stop_margin"]["rad"]>0
    checks={"dwell":run["criterion"]["ever_qualified"],
            "transfer_tracking":run["transfer_position_rms_m"]<=limits["tracking_cap_m"],
            "sampled_displacement":t["common_support_peaks"]["displacement_m"]["displacement_m"]<=limits["displacement_limit_m"],
            "insufficient_lower_margin":t["support"]["effective_margin_nm_rad"]>=limits["required_margin_nm_rad"],
            "torque_clipping":not any(run["clip_counts"]),"unassessed_payload_estimate":run["fit"]["mass_kg"] is not None}
    for reason,passed in checks.items():
        assert passed==(reason not in d["failure_reasons"])
    assert (d["status"]=="pass")==all(checks.values())
