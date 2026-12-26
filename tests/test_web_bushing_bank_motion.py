import json
from pathlib import Path

from scripts import audit_web_bushing_bank_camera as camera
from scripts import bound_web_bushing_bank_motion as sweep
from scripts import plan_web_bushing_bank as bank

BASE = Path("docs/physical_ai")


def test_bank_motion_bounds_and_camera_reproduce():
    assert sweep.audit() == json.loads((BASE / "web-bushing-bank-sweep-v1.json").read_text())
    source, _ = bank.choose.export.candidate()
    candidate = bank.build(source, 12)
    rows = camera.compare(source, candidate, bank.NAMES[:1])
    archive = json.loads((BASE / "web-bushing-bank-camera-v1.json").read_text())
    assert rows == archive["rows"][:3]
    assert all(sum(r["transitions"].values()) == camera.camera.GRID**2 for r in archive["rows"])
