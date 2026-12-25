import pytest

from scripts import plan_app_input_controls as study


def test_dependencies_do_not_treat_proposals_as_completed():
    plan = study.plan(134217728)
    rows = {r["case_id"]:r for r in plan["rows"]}
    assert {k for k,r in rows.items() if r["status"]=="candidate"} == {"smoke","stress-base"}
    assert rows["stress-combined"]["status"] == "awaiting_prerequisites"
    done = [rows[k]["sha256"] for k in ("smoke","stress-base")]
    declared = {r["case_id"]:r for r in study.plan(134217728,done)["rows"]}
    assert declared["thin-wall"]["status"] == "awaiting_prerequisites"
    after = {r["case_id"]:r for r in study.plan(134217728,attested_sha256=done)["rows"]}
    assert after["thin-wall"]["status"] == after["stress-mesh"]["status"] == "candidate"
    assert after["stress-combined"]["status"] == "awaiting_prerequisites"
    assert not plan["submission_authorized"]


def test_payload_limit_and_invalid_digest():
    rows = {r["case_id"]:r for r in study.plan(1)["rows"]}
    assert rows["stress-base"]["status"] == "outside_payload_screen"
    with pytest.raises(ValueError, match="SHA-256"):
        study.plan(100,"not-a-hash".split())
    with pytest.raises(ValueError, match="Positive"):
        study.plan(0)


def test_attested_descendants_cannot_bypass_missing_control():
    initial = {r["case_id"]: r for r in study.plan(134217728)["rows"]}
    partial = [initial[k]["sha256"] for k in ("stress-mesh", "stress-texture")]
    rows = {r["case_id"]: r for r in study.plan(134217728, attested_sha256=partial)["rows"]}
    assert rows["stress-mesh"]["status"] == "attested_missing_prerequisites"
    assert rows["stress-texture"]["missing_prerequisites"] == ["stress-base"]
    assert rows["stress-combined"]["status"] == "awaiting_prerequisites"
    complete = partial + [initial["stress-base"]["sha256"]]
    rows = {r["case_id"]: r for r in study.plan(134217728, attested_sha256=complete)["rows"]}
    assert rows["stress-combined"]["status"] == "candidate"


def test_mismatched_manifest_rejected(monkeypatch):
    original = study.read_pinned
    def altered(name):
        doc = original(name)
        if "payload" in name:
            doc["cases"][0]["sha256"] = "0"*64
        return doc
    monkeypatch.setattr(study,"read_pinned",altered)
    with pytest.raises(ValueError, match="mismatched"):
        study.plan(134217728)
