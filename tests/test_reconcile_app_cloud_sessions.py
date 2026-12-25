from copy import deepcopy

import pytest

from scripts.reconcile_app_cloud_sessions import reconcile
from tests.test_check_app_cloud_schedule import schedule
from tests.test_check_app_session_receipt import fixture


def example():
    s = schedule()
    receipts = []
    for session in s["sessions"]:
        sid = session["session_id"]
        session["host_id"] = "host-" + sid
        session["plan"].update(quote_host_id=session["host_id"], quote_storage_id=session["storage_id"],
                               quote_reference="quote-" + sid)
        r = fixture()
        r.update(session_id=sid, run_id="run-" + sid, host_id=session["host_id"],
                 storage_id=session["storage_id"], quote_reference="quote-" + sid,
                 started_at=session["start_at"], shutdown_deadline="2026-12-25T" + ("18" if sid == "a" else "20") + ":00:00+09:00",
                 deallocated_at="2026-12-25T" + ("17" if sid == "a" else "19") + ":59:00+09:00",
                 quoted_max_usd="7")
        r["residual_resources"][0]["id"] = session["storage_id"]
        r["charges"][0].update(id="charge-" + sid, run_id=r["run_id"], host_id=r["host_id"])
        receipts.append(r)
    return s, receipts


def test_reconcile_complete_and_missing():
    schedule, receipts = example()
    result = reconcile(schedule, receipts)
    assert result["status"] == "declared_reconciled"
    assert result["posted_usd"] == "10" and result["planned_usd"] == "14.26"
    assert not result["spending_authorized"]
    assert "b:receipt_missing" in reconcile(schedule, receipts[:1])["blockers"]


def test_binding_window_cost_and_pending():
    schedule, receipts = example()
    receipts[0]["quote_reference"] = "other"
    receipts[0]["charges"][0].update(status="pending", usd="9")
    receipts[1]["residual_resources"][0]["id"] = "other"
    schedule["budget_usd"] = "12"
    blockers = reconcile(schedule, receipts)["blockers"]
    assert {"a:receipt_binding_mismatch", "a:billing_pending", "a:quote_exceeded",
            "b:storage_cleanup_missing", "planned_budget_exceeded", "schedule_budget_exceeded"} <= set(blockers)
    receipts[0]["shutdown_deadline"] = "2026-12-25T18:01:00+09:00"
    assert "a:outside_planned_window" in reconcile(schedule, receipts)["blockers"]


def test_duplicate_charges_and_runs_rejected():
    schedule, receipts = example()
    bad = deepcopy(receipts)
    bad[1]["run_id"] = bad[0]["run_id"]
    with pytest.raises(ValueError, match="duplicate"):
        reconcile(schedule, bad)
    receipts[1]["charges"][0]["id"] = receipts[0]["charges"][0]["id"]
    with pytest.raises(ValueError, match="multiple sessions"):
        reconcile(schedule, receipts)
