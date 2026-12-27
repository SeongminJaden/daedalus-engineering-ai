import hashlib

import pytest

from scripts import prepare_web_bushing_seat_case as study


def receipt(blob):
    sha = hashlib.sha256(blob).hexdigest()
    return dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                input_sha256=sha, output_sha256=sha, run_id="synthetic", build="synthetic",
                preset="synthetic", receipt_reference="local control", settings_sha256=study.digest(b"control"),
                quoted_credits=0, posted_debit=0, elapsed_seconds=0)


def test_authored_input_and_receipt_guards():
    blob = study.build()
    assert study.digest(blob) == study.digest(study.build())
    support = study.measures(blob)
    assert support["state"] == "partial_seat"
    assert support["acceleration_interval_m_s2"]["max_m_s2"] == pytest.approx(5.700142, abs=1e-6)
    for changed in (dict(track="app"), dict(input_sha256=study.digest(b"other")),
                    dict(output_sha256=study.digest(b"other")), dict(posted_debit=1)):
        with pytest.raises(ValueError):
            study.review(dict(receipt(blob), **changed), blob)


def test_identity_review_keeps_support_and_camera():
    blob = study.build()
    result = study.review(receipt(blob), blob)
    evidence = result["evidence"]
    assert evidence["source_support"] == evidence["output_support"]
    assert not evidence["topology"]["changed_surface_nodes"]
    assert all(all(k.split("_to_")[0] == k.split("_to_")[1] for k in row["transitions"])
               for row in evidence["camera"])
    assert not result["service_provenance_verified"]
