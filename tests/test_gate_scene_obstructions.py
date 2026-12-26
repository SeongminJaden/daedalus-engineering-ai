import json

import pytest

from scripts import screen_gate_scene_obstructions as screen
from scripts.prepare_animated_slide import parse, encode


@pytest.fixture(scope="module")
def controls():
    return screen.measure(screen.gate.source_blob()), screen.measure(screen.obstruction_control())


def test_synthetic_obstruction_is_distinct_from_expected_contact(controls):
    source, changed = controls
    assert source["status"] == changed["status"] == "measured"
    assert source["stationary_bounds_comparison"]["added"] == []
    assert changed["stationary_bounds_comparison"]["added"] == ["synthetic-obstruction"]
    assert source["unexpected_zero_pairs"] == 0
    assert changed["unexpected_zero_pairs"] == 1
    pairs = {(r["moving"], r["stationary"]): r for r in changed["pairs"]}
    obstruction = pairs[("transfer-gate", "synthetic-obstruction")]
    assert not obstruction["expected_contact"]
    assert 0 < obstruction["zero_samples"] < screen.SAMPLES
    assert pairs[("transfer-gate", "transfer-pivot")]["expected_contact"]
    assert pairs[("transfer-gate", "transfer-deck")]["minimum_mm"] == pytest.approx(10, abs=.01)


def test_removed_static_geometry_is_reported():
    doc, binary = parse(screen.gate.source_blob())
    index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == "transfer-deck"]
    # Expected contact parts cannot silently disappear.
    doc["scenes"][doc.get("scene", 0)]["nodes"].remove(index)
    result = screen.measure(encode(doc, binary))
    assert result["status"] == "unresolved"


def test_receipt_must_bind_candidate(controls):
    blob = screen.gate.source_blob()
    receipt = dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
                   source_sha256=screen.gate.sha(blob), output_sha256="0" * 64,
                   settings_sha256="1" * 64, run_id="synthetic", build="synthetic")
    with pytest.raises(ValueError, match="mismatched"):
        screen.review_web(receipt, blob)
