import json
import pytest

from scripts.build_app_return_evidence import packet as app_packet
from scripts.build_web_thread_evidence import packet as web_packet
from scripts.prepare_web_thread_animation import animated
from scripts.audit_web_thread_clip_return import frozen_channel
from scripts.audit_app_landmark_influence import FIXTURE


def test_web_motion_and_geometry_bind_same_assets():
    source, _ = animated()
    result = web_packet(frozen_channel(source, "translation"), source)
    assert result["motion"]["status"] == "outside_screen"
    assert result["clearance"]["status"] == "outside_screen"
    for screen in ("motion", "clearance"):
        assert result[screen]["source_sha256"] == result["source_sha256"]
        assert result[screen]["supplied_sha256"] == result["supplied_sha256"]


def test_app_influence_requires_explicit_landmarks():
    with pytest.raises(ValueError, match="asset-bound"):
        app_packet("bin", b"", 1, landmark_influence=True)


def test_app_influence_cannot_bind_wrong_assets():
    doc = json.loads(FIXTURE.read_bytes())
    doc["asset_sha256"] = dict(source="0"*64, supplied="1"*64)
    from scripts.compare_app_landmark_registration import bind
    with pytest.raises(ValueError, match="hashes"):
        bind(json.dumps(doc).encode(), "2"*64, "1"*64)


def test_app_bound_influence_packet(monkeypatch):
    from scripts import build_app_return_evidence as evidence
    import hashlib
    source = "0"*64
    blob = b"synthetic supplied file"
    supplied = hashlib.sha256(blob).hexdigest()
    doc = json.loads(FIXTURE.read_bytes())
    doc["asset_sha256"] = dict(source=source, supplied=supplied)
    monkeypatch.setitem(evidence.CASES, "bin", (lambda data, tol: dict(source_sha256=source), "section_bounds_mm"))
    result = evidence.packet("bin", blob, 1, landmarks=json.dumps(doc).encode(), landmark_influence=True)
    assert result["landmark_influence"]["input_sha256"] == result["landmark_registration"]["input_sha256"]
    doc["asset_sha256"]["supplied"] = "1"*64
    with pytest.raises(ValueError, match="hashes"):
        evidence.packet("bin", blob, 1, landmarks=json.dumps(doc).encode(), landmark_influence=True)
