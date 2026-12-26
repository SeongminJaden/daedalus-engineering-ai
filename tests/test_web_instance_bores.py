import json
from pathlib import Path

from scripts import audit_web_instance_bores as study


def test_archive_and_reproduction():
    report = study.audit()
    assert report == json.loads(Path("docs/physical_ai/web-instance-bores-v1.json").read_text())
    assert len(report["rows"]) == 12
    assert all(r["status"] == "measured" and r["samples"] == 48 for r in report["rows"])
    assert min(r["candidate_min_clearance_mm"] for r in report["rows"]) > 0
    assert max(r["max_radial_error_um"] for r in report["rows"]) < .2


def test_shrunken_bore_is_detected():
    source, _ = study.bank.bank.choose.export.candidate()
    base = study.compact.compact(study.bank.build(study.bank.bank.build(source, 12)))
    parts = study.scene.scene_parts(base)
    vertices, _ = parts[study.bore.NODE]
    center = (vertices.min(axis=0)+vertices.max(axis=0))/2
    damaged = study.bore.shrunken_control(base, center)
    rows = study.compare(base, damaged)
    first = next(r for r in rows if r["node"] == study.bore.NODE)
    assert first["status"] == "measured"
    assert first["candidate_min_clearance_mm"] < 0
    assert first["max_radial_error_um"] > 400
