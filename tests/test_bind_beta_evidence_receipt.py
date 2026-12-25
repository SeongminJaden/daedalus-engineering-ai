import pytest

from scripts.bind_beta_evidence_receipt import bind


def fixture():
    packet = dict(schema="daedalus.web_motion_evidence.v1", supplied_sha256="b" * 64)
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", run_id="synthetic-1",
                   input_sha256="a" * 64, output_sha256="b" * 64, status="completed",
                   build="synthetic", preset="test", receipt_reference="local-test",
                   elapsed_seconds=12, quoted_credits=2, posted_debit=1)
    return packet, receipt


def test_bound_receipt_is_not_authentication():
    p, r = fixture()
    result = bind(p, r, "a" * 64, "web")
    assert result["status"] == "fields_match"
    assert not result["receipt_authenticity_verified"]
    assert not result["spending_authorized"]


@pytest.mark.parametrize("field,value", [("input_sha256", "c" * 64),
                                         ("output_sha256", "c" * 64), ("track", "app")])
def test_mismatched_receipts_rejected(field, value):
    p, r = fixture()
    r[field] = value
    with pytest.raises(ValueError, match="mismatch"):
        bind(p, r, "a" * 64, "web")


def test_incomplete_and_over_quote_require_review():
    p, r = fixture()
    r.update(status="pending", posted_debit=3, build="")
    assert set(bind(p, r, "a" * 64, "web")["blockers"]) == {
        "completion_unverified", "missing_build", "debit_exceeds_quote"}
    r["posted_debit"] = "NaN"
    with pytest.raises(ValueError):
        bind(p, r, "a" * 64, "web")


def test_optional_unresolved_measurements_block_field_match():
    from scripts.bind_beta_evidence_receipt import bind

    a,b = "a"*64,"b"*64
    packet = dict(schema="daedalus.web_occlusion_evidence.v1",input_sha256=a,supplied_sha256=b,
                  measurement=dict(status="measured"),screen_sweep=dict(status="unresolved"))
    receipt = dict(schema="daedalus.beta_run_receipt.v1",track="web",run_id="test",
                   input_sha256=a,output_sha256=b,status="completed",build="test",preset="test",
                   receipt_reference="test",elapsed_seconds=1,quoted_credits=0,posted_debit=0)
    result = bind(packet,receipt,a,"web")
    assert result["status"] == "review_required"
    assert "local_screen_sweep_unresolved" in result["blockers"]
