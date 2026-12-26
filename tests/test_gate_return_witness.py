import xml.etree.ElementTree as ET

import pytest

from scripts import render_gate_return_evidence as witness


@pytest.fixture(scope="module")
def control():
    return witness.bounds.obstruction_control()


def receipt(blob):
    return dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
                source_sha256=witness.gate.sha(witness.gate.source_blob()),
                output_sha256=witness.gate.sha(blob), settings_sha256="1" * 64,
                run_id="synthetic", build="synthetic")


def test_bound_witness_compares_reference_and_candidate(control):
    result = witness.bound_sample(receipt(control), control, "synthetic-obstruction", witness.DEFAULT_TIMES)
    assert result["service_provenance_verified"] is False
    assert [r["candidate_state"] for r in result["frames"]] == [
        "separated", "separated", "surface_hit", "surface_hit"]
    assert all(r["reference_state"] == "node_absent" for r in result["frames"])
    result["stationary_node"] = "node <&>"
    root = ET.fromstring(witness.render(result))
    assert root.attrib["viewBox"] == "0 0 880 721"
    assert "node <&>" in "".join(root.itertext())


def test_existing_node_and_invalid_inputs(control):
    result = witness.sample(witness.gate.source_blob(), "transfer-pivot", (0., .5))
    assert all(r["candidate_state"] == r["reference_state"] == "surface_hit" for r in result["frames"])
    with pytest.raises(ValueError, match="stationary"):
        witness.sample(control, "transfer-gate", (0.,))
    for times in ((), (.5, .1), (float("nan"),), (1.1,)):
        with pytest.raises(ValueError, match="sample times"):
            witness.sample(control, "synthetic-obstruction", times)
    with pytest.raises(ValueError, match="mismatched"):
        witness.bound_sample(dict(receipt(control), output_sha256="0" * 64), control,
                             "synthetic-obstruction", (0.,))
    with pytest.raises(ValueError, match="APP requires"):
        witness.bound_sample(dict(receipt(control), track="APP"), control,
                             "synthetic-obstruction", (0.,))
