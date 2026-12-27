from copy import deepcopy
import json

from scripts.check_app_cloud_session_plan import EVIDENCE
from scripts.check_app_host_evidence import REQUIRED
from scripts.check_app_session_bundle import screen
from scripts.check_app_cloud_session_plan import timestamp
from pathlib import Path

NOW = "2026-12-25T15:00:00+09:00"


def fixture():
    host = dict(schema="daedalus.app_host_evidence.v1", provider="azure", host_type="cloud_gpu",
                host_id="synthetic-host", evidence={
                    k: dict(verified=True, host_id="synthetic-host", reference="synthetic:" + k,
                            valid_from="2026-12-25T00:00:00+09:00",
                            valid_until="2026-12-26T00:00:00+09:00") for k in REQUIRED},
                hardware=dict(os="ubuntu", os_version="24.04", arch="x86_64", physical_cpu_cores=12,
                              cpu_threads=24, ram_gib=64, exposed_vram_gib=16, workspace_bytes=10**12,
                              gpu_vendor="nvidia", driver_version="570.26", memory_overclock_disabled=True))
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-cloud-session-example-v1.json"
    plan = json.loads(path.read_text())
    plan.update(evidence=dict.fromkeys(EVIDENCE, True), quote_host_id="synthetic-host",
                quote_provider="azure", quote_storage_id="synthetic-disk", quote_reference="synthetic:quote",
                quote_max_usd="8")
    return dict(schema="daedalus.app_session_bundle.v1", host=host, plan=plan, storage_id="synthetic-disk")


def test_bound_declarations_only_allow_manual_review():
    result = screen(fixture(), NOW)
    assert result["status"] == "ready_for_manual_review"
    assert not result["spending_authorized"] and not result["resource_actions_taken"]


def test_quote_from_different_host_and_expiring_evidence_block():
    record = fixture()
    record["plan"]["quote_host_id"] = "different-host"
    record["host"]["evidence"]["billing"]["valid_until"] = "2026-12-25T16:00:00+09:00"
    blockers = screen(record, NOW)["blockers"]
    assert "quote_host_storage_binding_unverified" in blockers
    assert "host_evidence_expires_during_session:billing" in blockers


def test_unknown_host_approval_and_quote_expiry_block():
    record = fixture()
    record["host"]["evidence"]["host_approval"]["verified"] = False
    record["plan"]["quote_valid_until"] = "2026-12-25T16:00:00+09:00"
    blockers = screen(record, NOW)["blockers"]
    assert "host:unverified:host_approval" in blockers
    assert "quote_expires_during_session" in blockers


def test_quote_ceiling_must_cover_estimate_and_fit_budget():
    record = fixture()
    del record["plan"]["quote_max_usd"]
    assert "plan:quote_limit_unverified" in screen(record, NOW)["blockers"]
    record["plan"]["quote_max_usd"] = "7"
    assert "plan:quote_below_estimate" in screen(record, NOW)["blockers"]
    record["plan"]["quote_max_usd"] = "11"
    assert "plan:quote_exceeds_session_budget" in screen(record, NOW)["blockers"]
