import pytest

from scripts.compare_web_pin_pair_sweep import compare
from scripts.prepare_complex_workcell_motion import build
from scripts.audit_web_single_pin_channel import drop_channel
from scripts.prepare_complex_workcell_motion import TRACKS
from scripts.bind_beta_evidence_receipt import bind
from tests.test_bind_beta_evidence_receipt import fixture


def test_pair_sweep_identity_and_static_channel():
    source, _ = build()
    same = compare(source)
    assert same["status"] == "bounded"
    assert same["source"] == same["supplied"]
    assert same["supplied"]["minimum_lower_bound_mm"] > 0
    frozen = compare(drop_channel(source, next(iter(TRACKS))))
    assert frozen["status"] == "bounded"
    assert frozen["supplied_sha256"] != frozen["source_sha256"]


def test_invalid_subdivision_and_receipt_binding():
    with pytest.raises(ValueError):
        compare(build()[0], 3)
    p, r = fixture()
    p["pin_pair_sweep"] = dict(source_sha256="a"*64, supplied_sha256="c"*64, status="bounded")
    with pytest.raises(ValueError, match="Pin pair sweep"):
        bind(p, r, "a"*64, "web")
    p["pin_pair_sweep"].update(supplied_sha256="b"*64, status="unresolved")
    assert "local_pin_pair_sweep_unresolved" in bind(p, r, "a"*64, "web")["blockers"]
