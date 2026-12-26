import json
import os
from pathlib import Path

import numpy as np
import pytest

from scripts.check_workcell_tilted_gauge import audit, gauge, POSES


def test_tilted_axis_distance_and_witness():
    point = [0.02, 0., 0.]
    triangles = np.array([[point, point, point]])
    result = gauge(triangles, [0, 0, 0], 30, 0, radius=.01)
    assert result["clearance_um"] == pytest.approx((.02*np.cos(np.pi/6)-.01)*1e6)
    assert np.linalg.norm(np.array(result["witness_m"])-result["axis_point_m"]) == pytest.approx(.02*np.cos(np.pi/6))
    with pytest.raises(ValueError, match="Invalid gauge"):
        gauge(triangles, [0, 0, 0], 90, 0)


def test_registered_full_depth_tilts():
    path = os.getenv("TILTED_GAUGE_REPORT")
    report = json.loads(Path(path).read_text()) if path else audit()
    assert len(report["rows"]) == 36*len(POSES)
    assert report["summaries"][0]["sign_changes"] == {"12": 0, "14": 0}
    for summary in report["summaries"]:
        assert summary["sign_changes"]["14"] == 0
        if summary["tilt_deg"] == .05:
            assert summary["sign_changes"]["12"] == 36
            witness = summary["witnesses"]["12"]
            assert (witness["source"]["clearance_um"] > 0) != (witness["candidate"]["clearance_um"] > 0)


def test_static_return_guard():
    from scripts.check_workcell_tilted_gauge import SOURCE, source_bytes
    from scripts.prepare_complex_workcell_motion import build
    from scripts.audit_workcell_motion_return_quality import check_static_bushings

    assert check_static_bushings(source_bytes(SOURCE))
    with pytest.raises(ValueError, match="static GLB"):
        audit(build()[0])
