import hashlib

import pytest

from projects.manipulator import embodiment_light_guide_entry_replay as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_trace_and_budget_failure_block_witness(report):
    run=report["entry"]["run"]
    assert report["entry"]["ik"]["within_joint_limits"] and report["entry"]["ik"]["position_status"]=="reached"
    assert all(run["checks"].values()) and run["terminal_error_m"]<=report["limits"]["goal_limit_m"]
    assert run["stress_pa"]==max(r["stress_pa"] for r in run["beam"])
    assert report["caps"]["stress_pa"]<run["stress_pa"]<report["limits"]["stress_limit_pa"]
    assert report["result"]["handoff"] is None and report["witness"]["decision"] is None
    assert report["witness"]["status"]=="blocked_by_entry"
    assert hashlib.sha256(study.adapter.io.io.prior.encoded(report).encode()).hexdigest()==(
        "c97a4d80ce46badea5d581bba24c47dd50e3cabd29e4b12da91066f4120dd51c")


def test_handoff_uses_achieved_state_and_rejects_changed_start(report):
    run=report["entry"]["run"]
    result=study.disposition(run,report["start"],report["identity"],dict(report["caps"],stress_pa=run["stress_pa"]))
    assert result["handoff"]=={k:run["trace"][-1][k] for k in study.STATE}
    assert result["handoff"]["q_rad"]!=result["handoff"]["reference_q_rad"]
    with pytest.raises(ValueError,match="release"):
        study.disposition(run,result["handoff"],report["identity"],report["caps"])
