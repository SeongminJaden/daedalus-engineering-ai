import hashlib

import pytest
import trimesh

from scripts import prepare_web_bushing_seat_case as study
from scripts.prepare_animated_slide import encode
from scripts.audit_workcell_topology import topology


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
    assert study.draft_support_issue(result, 5.6) is None
    assert study.draft_components_issue(result) is None


def test_directional_loss_is_bound_to_authored_source():
    source = study.build()
    doc, binary = study.parse(source)
    node, = (n for n in doc["nodes"] if n.get("name") == study.BUSHING)
    node["translation"] = [-.042, 0, 0]
    returned = encode(doc, binary)
    result = study.review(dict(receipt(source), output_sha256=study.digest(returned)), returned)
    draft = study.draft_support_issue(result, 5.6)
    assert draft["source_interval"]["max_m_s2"] > 5.6 > draft["returned_interval"]["max_m_s2"]
    assert not draft["submission_authorized"] and draft["output_sha256"] == study.digest(returned)
    assert study.draft_support_issue(result, 6.) is None
    with pytest.raises(ValueError):
        study.draft_support_issue(result, float("nan"))


def test_connectivity_distinguishes_remeshing_from_detached_stock():
    box = trimesh.creation.box()
    other = box.copy()
    other.apply_translation([3, 0, 0])
    original = topology(box)
    remeshed = topology(box.subdivide())
    detached = topology(trimesh.util.concatenate([box, other]))
    pairs = dict(remeshed=dict(source=original, candidate=remeshed),
                 detached=dict(source=original, candidate=detached))
    changes = study.connectivity_changes(dict(changed_bushing_topology=pairs))
    assert "remeshed" not in changes
    assert changes["detached"]["delta"]["components"] == 1
    packet = dict(schema="daedalus.web_bushing_seat_review.v1", track="web", run_id="control",
                  build="synthetic", settings_sha256=study.digest(b"settings"),
                  evidence=dict(source_sha256=study.digest(study.build()), output_sha256=study.digest(b"control"),
                                connectivity_changes=changes))
    draft = study.draft_components_issue(packet)
    assert draft["node"] == "detached" and not draft["submission_authorized"]
