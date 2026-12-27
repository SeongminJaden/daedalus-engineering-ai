import pytest

from scripts import draft_web_bushing_issue as draft


@pytest.mark.parametrize("kind,mechanism", [("bore", "bore_clearance"), ("material", "material")])
def test_synthetic_faults_produce_separate_local_drafts(kind, mechanism):
    control = draft.control(kind)
    result = control["draft"]
    assert control["synthetic"] and result["status"] == "local_draft"
    assert result["mechanism"] == mechanism and result["witnesses"]
    assert not result["service_provenance_verified"] and not result["submission_authorized"]
    assert "cause is unconfirmed" in result["markdown"]


def test_receipt_requires_matching_web_identity():
    source, _ = draft.gate.surface.material.build()
    receipt = dict(schema="daedalus.workcell_bushing_receipt.v1", track="WEB", status="completed",
                   source_sha256=draft.sha(source), output_sha256=draft.sha(source),
                   settings_sha256=draft.sha(b"settings"), run_id="control", build="control")
    draft.bind(receipt, source, source)
    for changes in (dict(track="APP"), dict(status="pending"), dict(output_sha256="wrong"),
                    dict(run_id="bad\nline"), dict(settings_sha256="")):
        with pytest.raises(ValueError):
            draft.bind(dict(receipt, **changes), source, source)
    assert draft.draft(receipt, source, source)["status"] == "no_draft"
