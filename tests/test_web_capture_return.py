import json
from pathlib import Path

import pytest

from scripts.audit_web_capture_return import compare, controls
from scripts.bind_beta_evidence_receipt import bind
from scripts.prepare_complex_workcell_motion import build


def test_capture_controls_reproduce():
    result = controls()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-capture-return-controls-v1.json"
    assert result == json.loads(archive.read_text())
    identity, dropped = result["identity"], result["dropped_second_pin"]
    assert identity["source_ready_times_s"] == identity["supplied_ready_times_s"]
    assert len(identity["source_ready_times_s"]) == 5
    assert dropped["lost_times_s"] == identity["source_ready_times_s"]
    assert dropped["supplied_ready_times_s"] == []


def test_invalid_capture_inputs_and_bound_receipt():
    source, _ = build()
    with pytest.raises(ValueError):
        compare(source, times=(.5, .5))
    assert compare(b"bad", times=(.5,))["status"] == "unresolved"
    from scripts.prepare_complex_workcell_motion import SHA
    a, b = "a"*64, "b"*64
    p = dict(schema="daedalus.web_motion_evidence.v1", supplied_sha256=b,
             source_motion_sha256=a, source_geometry_sha256=SHA,
             capture=dict(source_sha256=a, supplied_sha256="c"*64, status="measured"))
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", run_id="test",
                   input_sha256=a, output_sha256=b, status="completed", build="test", preset="test",
                   receipt_reference="test", elapsed_seconds=1, quoted_credits=0, posted_debit=0)
    with pytest.raises(ValueError, match="Capture source"):
        bind(p, receipt, a, "web")
    p["capture"] = dict(status="unresolved")
    with pytest.raises(ValueError):
        bind(p, receipt, a, "web")

    p["capture"] = dict(source_sha256=a, supplied_sha256=b, status="unresolved")
    assert "local_capture_unresolved" in bind(p, receipt, a, "web")["blockers"]
