import pytest

from scripts import witness_complex_pin_clearance as witness
from scripts.prepare_animated_slide import parse, encode


@pytest.fixture(scope="module")
def control():
    name = "complex-workcell-002.glb"
    raw = witness.source.source_bytes(name)
    candidate, _ = witness.quantize.quantize(raw, 12)
    return name, raw, candidate


def test_sign_witnesses_match_registered_control(control):
    name, _, candidate = control
    result = witness.measure(name, candidate, with_camera=False)
    assert result["changed_sign_samples"] == 864
    assert result["unresolved_samples"] == 0
    assert len(result["nodes"]) == 36
    assert result["camera"]["status"] == "not_requested"
    for row in result["nodes"]:
        if row["changed_sign"]:
            w = row["witness"]
            assert (w["source_metric_um"] > 0) != (w["candidate_metric_um"] > 0)
            assert row["max_metric_delta_um"] >= abs(w["source_metric_um"] - w["candidate_metric_um"])


def test_missing_node_is_unknown_not_zero_error(control):
    name, raw, _ = control
    doc, binary = parse(raw)
    index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == "bushing-0-0"]
    doc["scenes"][doc.get("scene", 0)]["nodes"].remove(index)
    result = witness.measure(name, encode(doc, binary), with_camera=False)
    row, = [r for r in result["nodes"] if r["node"] == "bushing-0-0"]
    assert row["resolved"] == 0 and row["unresolved"] > 0
    assert row["max_metric_delta_um"] is None and row["witness"] is None


def test_external_resources_and_unknown_source_rejected(control):
    name, raw, _ = control
    doc, binary = parse(raw)
    doc["buffers"][0]["uri"] = "external.bin"
    with pytest.raises(ValueError, match="self-contained"):
        witness.measure(name, encode(doc, binary))
    with pytest.raises(ValueError, match="Unknown source"):
        witness.measure("other.glb", raw)
