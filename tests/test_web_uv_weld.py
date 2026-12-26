import json
from pathlib import Path

import pytest

from scripts import screen_web_uv_weld as weld


def test_archived_weld_and_unsafe_control():
    report = weld.audit()
    assert report == json.loads(Path("docs/physical_ai/web-uv-weld-v1.json").read_text())
    safe, unsafe = report["rows"]
    assert safe["max_rgb_error"] == 0
    assert unsafe["bytes_saved"] > 0
    assert unsafe["max_seam_rgb_error"] > 0


def test_unknown_key_rejected():
    with pytest.raises(ValueError):
        weld.weld(b"", "unknown")
