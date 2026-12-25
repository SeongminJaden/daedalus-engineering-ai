import hashlib
import json
from pathlib import Path

import pytest

from scripts.compare_app_landmark_registration import bind
from scripts.build_web_occlusion_evidence import packet
from scripts.prepare_web_occlusion_workcell import prepare


def test_landmarks_must_match_both_assets():
    doc = json.loads(Path("docs/physical_ai/app-landmarks-synthetic-v1.json").read_bytes())
    source, supplied = "a"*64, "b"*64
    doc["asset_sha256"] = dict(source=source, supplied=supplied)
    raw = json.dumps(doc).encode()
    assert bind(raw, source, supplied)["asset_sha256"] == doc["asset_sha256"]
    with pytest.raises(ValueError):
        bind(raw, source, "c"*64)
    with pytest.raises(ValueError):
        bind(raw, "c"*64, supplied)


def test_screen_packet_binds_surface_to_same_glb(monkeypatch):
    import scripts.build_web_occlusion_evidence as evidence
    import scripts.compare_web_screen_surface as surface
    source, _ = prepare()
    sha = hashlib.sha256(source).hexdigest()
    monkeypatch.setattr(evidence, "compare", lambda blob: dict(
        source_sha256=sha, supplied_sha256=sha, rows=[], status="measured"))
    monkeypatch.setattr(surface, "compare", lambda blob: dict(
        source_sha256=sha, supplied_sha256="wrong"))
    with pytest.raises(ValueError):
        packet(source, include_surface=True)
