import json
from pathlib import Path
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_table_adoption as model


def test_exact_discrete_deadline_and_stale_discard():
    result=dict(estimate_kg=.27576)
    assert model.decide(result,20_833_333)["controller_mass_kg"]==.27576
    assert model.decide(result,20_833_334)==dict(status="discarded_late",controller_mass_kg=.25)
    with pytest.raises(ValueError):
        model.decide(result,-1)


def test_archive_state_and_fallback_identity():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-table-adoption-v1.json"
    doc=json.loads(p.read_text())
    evidence=doc["deterministic_evidence"]
    fit=model.lut.timing.delayed.immediate.estimator
    matrix=fit.history.prior.matrix
    fb=matrix.reset.matched.timing.timing.prior.outbound.plant.prior.fb
    original=fb.dynamics.load(*fit.history.SOURCE)["run"]
    archive=fb.dynamics.load(*model.SOURCE)["deterministic_evidence"]
    receipt=evidence["receipt"]
    assert receipt["observations_sha256"]==archive["observations_sha256"]
    result=model.decide(receipt["result"],doc["measured_timing"]["live_lookup_ns"])
    assert result=={k:receipt[k] for k in result}
    run=evidence["run"]
    assert [c["controller_payload_kg"] for c in run["commands"]]==[.25,.25]+[result["controller_mass_kg"]]*23
    assert run["motion"]["control_tick_q_rad"][:3]==original["motion"]["control_tick_q_rad"][:3]
    assert evidence["comparison"]["late_fallback"]==matrix.metrics(original["motion"],original["hold"])
    assert evidence["timeout_control"]["status"]=="discarded_late"
