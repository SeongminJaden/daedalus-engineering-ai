from scripts import build_web_motion_evidence as evidence
from scripts import audit_web_motion_contract as contract


def test_optional_contract_is_bound_to_packet(monkeypatch):
    source, _ = contract.build()
    m = dict(source_sha256=contract.digest(source), tracks={})
    monkeypatch.setattr(evidence.motion, "audit", lambda blob: m)
    monkeypatch.setattr(evidence.envelopes, "compare", lambda *a: dict(pins={}))
    monkeypatch.setattr(evidence.bores, "compare", lambda *a: dict(source_sha256="b", rows=[]))
    monkeypatch.setattr(evidence.topology, "compare", lambda *a: dict(source_nodes=0, candidate_nodes=0,
                        missing_nodes=[], added_nodes=[], changed_nodes={}, weld_grid_m=1e-7))
    monkeypatch.setattr(evidence.timing, "events", lambda *a: {})
    assert "motion_contract" not in evidence.packet(source, .1, 1)
    packet = evidence.packet(source, .1, 1, motion_contract=True)
    assert packet["motion_contract"]["supplied_sha256"] == packet["supplied_sha256"]
    monkeypatch.setattr(contract, "compare", lambda blob: dict(source_sha256="wrong", supplied_sha256="wrong"))
    import pytest
    with pytest.raises(ValueError, match="asset mismatch"):
        evidence.packet(source, .1, 1, motion_contract=True)
