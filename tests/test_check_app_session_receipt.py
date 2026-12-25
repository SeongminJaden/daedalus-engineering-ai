import pytest

from scripts.check_app_session_receipt import review


def fixture():
    return dict(schema="daedalus.app_cloud_session_receipt.v1",run_id="synthetic-run",
                host_id="synthetic-host",deallocation_reference="synthetic-receipt",
                launch_verified=True,deallocation_verified=True,inventory_complete=True,billing_complete=True,
                started_at="2026-12-25T10:00:00+09:00",shutdown_deadline="2026-12-25T12:00:00+09:00",
                deallocated_at="2026-12-25T11:59:00+09:00",quoted_max_usd="10",
                residual_resources=[dict(id="disk",status="deleted",cleanup_verified=True)],
                charges=[dict(id="compute",run_id="synthetic-run",host_id="synthetic-host",currency="USD",category="compute",
                              status="posted",usd="5")])


def test_closed_declared_receipt_never_authorizes():
    r = review(fixture())
    assert r["status"] == "declared_closed" and r["elapsed_seconds"] == 7140
    assert not r["spending_authorized"] and not r["resource_actions_taken"]


def test_late_shutdown_pending_and_residual_costs():
    record = fixture()
    record["deallocated_at"] = "2026-12-25T12:01:00+09:00"
    record["residual_resources"][0]["status"] = "retained"
    record["charges"].append(dict(record["charges"][0],id="storage",category="storage",status="pending",usd="6"))
    b = review(record)["blockers"]
    assert {"shutdown_outside_deadline","residual_resource:disk","billing_pending","quote_exceeded"} <= set(b)


def test_duplicate_charge_and_wrong_host_run():
    record = fixture()
    record["charges"].append(record["charges"][0])
    with pytest.raises(ValueError, match="duplicate"):
        review(record)
    record = fixture()
    record["charges"][0]["run_id"] = "other"
    with pytest.raises(ValueError, match="another run"):
        review(record)


def test_missing_verification_is_not_closed():
    record = fixture()
    record["deallocation_verified"] = False
    assert review(record)["status"] == "review_required"

def test_zero_cost_requires_evidence():
    record = fixture()
    record["charges"] = []
    assert "zero_cost_unverified" in review(record)["blockers"]
    record["zero_cost_verified"] = True
    assert review(record)["status"] == "declared_closed"
