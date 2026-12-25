import copy
import json
from pathlib import Path

import pytest

from scripts.check_app_cloud_schedule import audit
from scripts.check_app_cloud_session_plan import EVIDENCE, timestamp
from tests.test_check_app_cloud_session_plan import plan, NOW


def schedule():
    p = plan()
    p["evidence"] = dict.fromkeys(EVIDENCE, True)
    return dict(schema="daedalus.app_cloud_schedule.v1", budget_usd="20",
                sessions=[dict(session_id="a",storage_id="disk-a",start_at="2026-12-25T16:00:00+09:00",plan=p),
                          dict(session_id="b",storage_id="disk-b",start_at="2026-12-25T18:00:00+09:00",plan=copy.deepcopy(p))])


def test_nonoverlapping_estimate_and_manual_review():
    r = audit(schedule(), NOW)
    assert r["total_usd"] == "14.26"
    assert r["status"] == "ready_for_manual_review" and not r["spending_authorized"]


def test_overlap_and_global_cap():
    s = schedule()
    s["sessions"][1]["start_at"] = "2026-12-25T17:59:00+09:00"
    s["budget_usd"] = "14.25"
    r = audit(s, NOW)
    assert {"overlap:a:b","schedule_budget_exceeded"} <= set(r["blockers"])


def test_unknown_cost_expiry_and_reused_storage():
    s = schedule()
    s["sessions"][0]["plan"]["vm_usd_per_hour"] = None
    s["sessions"][1]["start_at"] = "2026-12-26T00:00:00+09:00"
    r = audit(s, NOW)
    assert r["total_usd"] is None and "total_cost_unknown" in r["blockers"]
    assert "b:quote_does_not_cover_session" in r["blockers"]
    s["sessions"][1]["storage_id"] = "disk-a"
    with pytest.raises(ValueError, match="Storage"):
        audit(s, NOW)


def test_published_synthetic_schedule_is_blocked():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-cloud-schedule-example-v1.json"
    r = audit(json.loads(path.read_text()), NOW)
    assert len(r["sessions"]) == 5 and r["total_usd"] == "99.01"
    assert r["status"] == "blocked" and not r["spending_authorized"]
