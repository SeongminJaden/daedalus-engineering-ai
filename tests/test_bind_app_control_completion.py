import pytest

from scripts.bind_app_control_completion import completion


def fixture():
    a,b = "a"*64,"b"*64
    return dict(manual_receipt_verified=True,billing_final_verified=True,control_pass_verified=True,verification_reference="synthetic",
                input_sha256=a,packet=dict(schema="daedalus.app_return_evidence.v1",supplied_sha256=b,
                    measurement=dict(source_sha256=a,supplied_sha256=b)),
                receipt=dict(schema="daedalus.beta_run_receipt.v1",track="app",run_id="synthetic",
                             input_sha256=a,output_sha256=b,status="completed",build="test",
                             preset="test",receipt_reference="test",elapsed_seconds=1,
                             quoted_credits=2,posted_debit=1))


def test_manual_binding_required():
    assert completion(fixture()) == "a"*64
    record = fixture()
    record["billing_final_verified"] = False
    with pytest.raises(ValueError,match="verification"):
        completion(record)


def test_wrong_track_and_unfinished_receipt_block():
    record = fixture()
    record["receipt"]["track"] = "web"
    with pytest.raises(ValueError,match="track"):
        completion(record)
    record = fixture()
    record["receipt"]["status"] = "pending"
    with pytest.raises(ValueError,match="review"):
        completion(record)

def test_measurement_must_match_input_and_output():
    record = fixture()
    record["packet"]["measurement"]["source_sha256"] = "c"*64
    with pytest.raises(ValueError,match="measurement"):
        completion(record)


def test_real_smoke_packet_binds_to_exact_planned_source():
    from scripts.build_app_return_evidence import packet
    from scripts.compare_app_conveyor_sections import source_bytes, digest

    source = source_bytes("conveyor-4.glb")
    evidence = packet("smoke", source, 0.1)
    assert evidence["measurement"]["source_sha256"] == digest(source)
    assert evidence["measurement"]["supplied_sha256"] == digest(source)
    assert evidence["measurement"]["passes_section_screen"]


def test_bound_smoke_unlocks_planning_only():
    from scripts.build_app_return_evidence import packet
    from scripts.compare_app_conveyor_sections import source_bytes, digest
    from scripts.plan_app_input_controls import plan

    source = source_bytes("conveyor-4.glb")
    p = packet("smoke",source,0.1)
    a,b = digest(source),p["supplied_sha256"]
    record = dict(manual_receipt_verified=True,billing_final_verified=True,control_pass_verified=True,verification_reference="synthetic",
                  input_sha256=a,packet=p,receipt=dict(schema="daedalus.beta_run_receipt.v1",
                  track="app",run_id="synthetic",input_sha256=a,output_sha256=b,status="completed",
                  build="test",preset="test",receipt_reference="test",elapsed_seconds=1,
                  quoted_credits=2,posted_debit=1))
    attested = completion(record)
    rows = {r["case_id"]:r for r in plan(134217728,attested_sha256=[attested])["rows"]}
    assert rows["smoke"]["status"] == "already_attested_complete"
    assert rows["roller"]["status"] == "candidate"

def test_failed_control_does_not_unlock_successors():
    record = fixture()
    record["control_pass_verified"] = False
    with pytest.raises(ValueError,match="control pass"):
        completion(record)


@pytest.mark.parametrize("failure", [
    {"passes_section_screen": False},
    {"status": "outside_screen"},
    {"sections": [{"status": "review_count"}]},
    {"sections": [{"passes_section_screen": False}]},
    {"sections": []},
])
def test_manual_pass_cannot_override_failed_local_measurement(failure):
    record = fixture()
    record["packet"]["measurement"].update(failure)
    with pytest.raises(ValueError, match="local screen"):
        completion(record)
