import json
from pathlib import Path

import numpy as np
import pytest

from scripts import audit_web_bank_dynamic_camera as camera
from scripts import plan_web_bushing_bank as bank
from scripts import screen_app_stereo_exposure as exposure

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_dynamic_camera_sample_matches_archive(monkeypatch):
    report = json.loads((ROOT / "web-bank-dynamic-camera-v1.json").read_text())
    source, _ = bank.choose.export.candidate()
    candidate = bank.build(source, 12)
    monkeypatch.setattr(camera, "TIMES", (.25, .5))
    node = bank.NAMES[0]
    result = camera.compare(source, candidate, [node])
    expected = [r for r in report["rows"] if r["node"] == node and r["time_s"] in (.25, .5)]
    assert result == expected
    assert report["lost_visible_rays"] == 0


def test_dynamic_camera_export_gate_binds_candidate():
    report = json.loads((ROOT / "web-bank-dynamic-camera-v1.json").read_text())
    checks = bank.dynamic_camera_checks(report["candidate_sha256"], report["source_sha256"])
    assert checks["dynamic_lost_visible_rays"] == 0
    assert checks["dynamic_max_depth_error_mm"] < .5
    with pytest.raises(ValueError):
        bank.dynamic_camera_checks("wrong", report["source_sha256"])


def test_dynamic_camera_rejects_nonidentity_rest_frame():
    source, _ = bank.choose.export.candidate()
    from scripts.prepare_animated_slide import parse, encode
    doc, binary = parse(source)
    pin, = [n for n in doc["nodes"] if n.get("name") == "pin-00-0"]
    pin["translation"] = [.001, 0, 0]
    with pytest.raises(ValueError):
        camera.moving_parts(encode(doc, binary))


def test_exposure_zero_motion_and_archived_tradeoff():
    report = json.loads((ROOT / "app-stereo-exposure-v1.json").read_text())
    blob = exposure.timing.visibility.gripper.reference()
    cams = exposure.timing.layout.cameras(exposure.timing.layout.LAYOUTS["front"])
    result = exposure.evaluate(blob, cams, [0, 0, 0], .02)
    assert result["max_blur_px"] < 1e-9
    assert result["center_error_mm"] < 1e-7
    rows = {(r["direction"], r["speed_m_s"], r["exposure_s"]):r for r in report["rows"]}
    sample = exposure.evaluate(blob, cams, [.2, 0, 0], .005)
    assert sample == rows["lateral", .2, .005]["result"]
    assert rows["lateral", .2, .002]["passes"]
    assert not rows["lateral", .2, .005]["passes"]
    assert rows["longitudinal", .2, .005]["passes"]
    with pytest.raises(ValueError):
        exposure.evaluate(blob, cams, np.zeros(3), -1.)
