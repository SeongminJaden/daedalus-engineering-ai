import json
from pathlib import Path

import pytest

from scripts.audit_app_conveyor_control_matrix import audit, control
from scripts.compare_app_conveyor_sections import source_bytes


def test_local_conveyor_controls():
    result = audit()
    controls = result["controls"]
    assert controls["identity"]["passes"]
    assert not controls["missing"]["passes"]
    assert all(r["supplied_count"] == 3 and r["max_edge_error_mm"] is None
               for r in controls["missing"]["sections"])
    assert not controls["shifted_2mm"]["passes"]
    assert all(r["supplied_count"] == 4 and r["max_edge_error_mm"] == pytest.approx(2)
               for r in controls["shifted_2mm"]["sections"])
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-conveyor-control-matrix-v1.json"
    assert result == json.loads(archive.read_text())
    with pytest.raises(ValueError):
        control(source_bytes("conveyor-4.glb"), "unknown")
