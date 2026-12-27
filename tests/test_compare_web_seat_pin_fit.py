import numpy as np
import pytest

from scripts import compare_web_seat_pin_fit as study
from scripts.prepare_animated_slide import encode


def test_fixed_axis_fit_distinguishes_shift_from_shape():
    plan = study.plan()
    assert plan["identity"]["status"] == plan["shifted"]["status"] == "measured"
    assert plan["identity"]["minimum_supplied_clearance_um"] == pytest.approx(249.78, abs=.1)
    assert plan["shifted"]["minimum_supplied_clearance_um"] == pytest.approx(-1750.15, abs=.1)
    assert not plan["service_result"]


def test_axis_outside_bore_is_unresolved_and_segments_can_be_reversed():
    source = study.case.build()
    doc, binary = study.case.parse(source)
    node, = (n for n in doc["nodes"] if n.get("name") == study.case.BUSHING)
    node["translation"][0] += .03
    result = study.compare(source, encode(doc, binary))
    assert result["status"] == "unresolved" and result["minimum_supplied_clearance_um"] is None
    edges = np.array([[[0., 0.], [1., 0.]], [[1., 1.], [1., 0.]],
                      [[0., 1.], [1., 1.]], [[0., 0.], [0., 1.]]])
    a, b = study.ordered_contour(edges)
    assert len(a) == len(b) == 4
    with pytest.raises(ValueError):
        study.ordered_contour(edges[:-1])


def test_bound_interference_draft_requires_positive_source_and_negative_return():
    source = study.case.build()
    shifted = study.shifted_control(source)
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=study.case.digest(source), output_sha256=study.case.digest(shifted),
                   run_id="synthetic", build="synthetic", preset="synthetic", receipt_reference="local",
                   settings_sha256=study.case.digest(b"settings"), quoted_credits=0,
                   posted_debit=0, elapsed_seconds=0)
    packet = study.review(receipt, shifted)
    draft = study.draft_interference(packet)
    assert draft["source_min_clearance_um"] > 0 > draft["returned_witness"]["clearance_um"]
    assert not draft["submission_authorized"]
    assert study.draft_interference(study.review(dict(receipt, output_sha256=study.case.digest(source)), source)) is None
    with pytest.raises(ValueError):
        study.review(receipt, source)
