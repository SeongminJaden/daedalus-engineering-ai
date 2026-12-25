import json
from pathlib import Path

import pytest

from scripts.project_complex_workcell_motion import audit, project


def test_pinhole_center_and_scale():
    pixels, depth = project([[0,0,2],[1,0,2]], [0,0,0], [0,0,1], [0,1,0],
                            width=100, height=100, vfov_deg=90)
    assert pixels[0] == pytest.approx([50,50])
    assert abs(pixels[1,0]-50) == pytest.approx(25)
    assert depth == pytest.approx([2,2])


def test_rejects_invalid_camera():
    with pytest.raises(ValueError, match="behind"):
        project([[0,0,-1]], [0,0,0], [0,0,1], [0,1,0])
    with pytest.raises(ValueError, match="up"):
        project([[0,0,1]], [0,0,0], [0,0,1], [0,0,1])


def test_workcell_projection_preserves_stagger():
    report = audit()
    saved = Path(__file__).resolve().parents[1] / "docs/physical_ai/complex-workcell-motion-projection-v1.json"
    assert json.loads(saved.read_text()) == report
    rows = report["rows"]
    first = next(r for r in rows if r["node"]=="pin-00-0" and r["time_s"]==.25)
    second = next(r for r in rows if r["node"]=="pin-01-0" and r["time_s"]==.25)
    assert first["frozen_displacement_px"] == pytest.approx(18.4858845)
    assert second["frozen_displacement_px"] == pytest.approx(0)
    assert all(r["depth_m"] > 0 for r in rows)
