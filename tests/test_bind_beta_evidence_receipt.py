import pytest

from scripts.bind_beta_evidence_receipt import bind
from scripts.prepare_complex_workcell_motion import SHA


def fixture():
    packet = dict(schema="daedalus.web_motion_evidence.v1", supplied_sha256="b" * 64,
                  source_motion_sha256="a" * 64, source_geometry_sha256=SHA)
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


def test_motion_source_and_visibility_are_bound():
    p, r = fixture()
    p["source_motion_sha256"] = "c" * 64
    with pytest.raises(ValueError, match="Motion source"):
        bind(p, r, "a" * 64, "web")
    p["source_motion_sha256"] = "a" * 64
    p["source_geometry_sha256"] = "c" * 64
    with pytest.raises(ValueError, match="Motion geometry"):
        bind(p, r, "a" * 64, "web")
    p["source_geometry_sha256"] = SHA
    p["lift_visibility"] = dict(source_sha256="a" * 64, candidate_sha256="c" * 64)
    with pytest.raises(ValueError, match="Lift visibility"):
        bind(p, r, "a" * 64, "web")
    p["lift_visibility"] = dict(source_sha256="a" * 64, candidate_sha256="b" * 64, status="unresolved")
    assert "local_lift_visibility_unresolved" in bind(p, r, "a" * 64, "web")["blockers"]


def test_optional_unresolved_measurements_block_field_match():
    from scripts.bind_beta_evidence_receipt import bind

    a,b = "a"*64,"b"*64
    packet = dict(schema="daedalus.web_occlusion_evidence.v1",input_sha256=a,supplied_sha256=b,
                  measurement=dict(status="measured",source_sha256=a,supplied_sha256=b),
                  screen_sweep=dict(status="unresolved"))
    receipt = dict(schema="daedalus.beta_run_receipt.v1",track="web",run_id="test",
                   input_sha256=a,output_sha256=b,status="completed",build="test",preset="test",
                   receipt_reference="test",elapsed_seconds=1,quoted_credits=0,posted_debit=0)
    result = bind(packet,receipt,a,"web")
    assert result["status"] == "review_required"
    assert "local_screen_sweep_unresolved" in result["blockers"]


@pytest.mark.parametrize("schema,track", [
    ("daedalus.app_return_evidence.v1", "app"),
    ("daedalus.web_occlusion_evidence.v1", "web"),
])
def test_nested_measurement_must_match_receipt_assets(schema, track):
    a, b = "a" * 64, "b" * 64
    _, receipt = fixture()
    receipt.update(track=track)
    packet = dict(schema=schema, input_sha256=a, supplied_sha256=b,
                  measurement=dict(source_sha256=a, supplied_sha256=b))
    assert bind(packet, receipt, a, track)["status"] == "fields_match"
    packet["measurement"]["source_sha256"] = "c" * 64
    with pytest.raises(ValueError, match="measurement source or output"):
        bind(packet, receipt, a, track)
    packet["measurement"]["source_sha256"] = a
    field = "texture_registration" if track == "app" else "screen_clearance"
    packet[field] = dict(source_sha256=a, supplied_sha256="c" * 64)
    with pytest.raises(ValueError, match=field):
        bind(packet, receipt, a, track)


def test_joint_visibility_is_bound_and_unresolved_blocks():
    p, r = fixture()
    p["joint_visibility"] = dict(source_sha256="a" * 64, supplied_sha256="c" * 64, status="measured")
    with pytest.raises(ValueError, match="Joint visibility"):
        bind(p, r, "a" * 64, "web")
    p["joint_visibility"].update(supplied_sha256="b" * 64, status="unresolved")
    assert "local_joint_visibility_unresolved" in bind(p, r, "a" * 64, "web")["blockers"]
