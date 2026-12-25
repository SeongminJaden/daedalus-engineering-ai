import json
from pathlib import Path

import pytest

from scripts.bound_web_workcell_static_sweep import bound, compare, controls, rigid_scene
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build, TRACKS
from scripts.audit_web_single_pin_channel import drop_channel
from scripts.bind_beta_evidence_receipt import bind
from tests.test_bind_beta_evidence_receipt import fixture


def test_controls_reproduce_and_resolve_plateau():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-workcell-static-sweep-v1.json"
    result = controls()
    assert result == json.loads(path.read_text())
    assert result["coarse"]["status"] == result["refined"]["status"] == "bounded"
    assert len(result["coarse"]["intervals"]) == 8
    assert len(result["refined"]["intervals"]) == 32
    assert any(r["node"] == "pin-00-0" and r["start_s"] == .25
               and r["end_s"] == .5 and r["lower_bound_mm"] > 3.99
               for r in result["coarse"]["intervals"])
    assert result["coarse"]["minimum_lower_bound_mm"] == 0


def test_reject_morph_and_invalid_subdivision():
    source, _ = build()
    doc, data = parse(source)
    pin = next(n for n in doc["nodes"] if n.get("name") == next(iter(TRACKS)))
    doc["meshes"][pin["mesh"]]["weights"] = [1.]
    morphed = encode(doc, data)
    with pytest.raises(ValueError, match="Morph"):
        rigid_scene(morphed)
    assert bound(morphed)["status"] == "unresolved"
    with pytest.raises(ValueError):
        bound(source, True)


def test_frozen_channel_and_receipt_binding():
    source, _ = build()
    report = compare(drop_channel(source, next(iter(TRACKS))))
    assert report["status"] == "bounded"
    assert report["source_sha256"] != report["supplied_sha256"]
    p, receipt = fixture()
    p["static_sweep"] = dict(source_sha256="a"*64, supplied_sha256="c"*64, status="bounded")
    with pytest.raises(ValueError, match="Static sweep"):
        bind(p, receipt, "a"*64, "web")
    p["static_sweep"].update(supplied_sha256="b"*64, status="unresolved")
    assert "local_static_sweep_unresolved" in bind(p, receipt, "a"*64, "web")["blockers"]


def test_motion_packet_binds_static_sweep():
    from scripts.build_web_motion_evidence import packet

    source, _ = build()
    result = packet(source, .1, 1., static_sweep=True)
    assert result["static_sweep"]["status"] == "bounded"
    assert result["static_sweep"]["source_sha256"] == result["source_motion_sha256"]
    assert result["static_sweep"]["supplied_sha256"] == result["supplied_sha256"]
