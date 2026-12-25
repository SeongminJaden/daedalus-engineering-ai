import pytest

from scripts.build_web_occlusion_evidence import observations, packet
from scripts.bind_beta_evidence_receipt import bind


def test_observations_separate_views_and_mechanisms():
    rows = [dict(view="elevated",transitions={"occluded_to_visible":25}),
            dict(view="original",transitions={"visible_to_occluded":2,"visible_to_target_miss":1})]
    assert observations(rows) == [
        dict(view="elevated",mechanism="source_occlusion_lost",rays=25),
        dict(view="original",mechanism="source_visibility_lost",rays=3)]


def test_packet_is_bound_to_source_and_never_claims_service(monkeypatch):
    a, b = "a"*64, "b"*64
    monkeypatch.setattr("scripts.build_web_occlusion_evidence.compare",
                        lambda blob:dict(source_sha256=a,supplied_sha256=b,status="measured",rows=[]))
    p = packet(b"synthetic")
    assert p["service_provenance"] is p["credit_debit"] is None
    receipt = dict(schema="daedalus.beta_run_receipt.v1",track="web",run_id="synthetic",
                   input_sha256=a,output_sha256=b,status="completed",build="test",
                   preset="test",receipt_reference="test",elapsed_seconds=1,
                   quoted_credits=0,posted_debit=0)
    assert bind(p,receipt,a,"web")["status"] == "fields_match"
    unresolved = dict(p,measurement=dict(status="unresolved"))
    assert "local_measurement_unresolved" in bind(unresolved,receipt,a,"web")["blockers"]
    with pytest.raises(ValueError,match="Packet input"):
        bind(p,dict(receipt,input_sha256="c"*64),"c"*64,"web")
