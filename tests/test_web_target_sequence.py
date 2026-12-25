import json
import struct
from pathlib import Path

import pytest

from scripts.audit_web_target_sequence import audit, controls, freeze_target


def test_sequence_controls_reproduce_and_detect_frozen_target():
    result = controls()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-target-sequence-controls-v1.json"
    assert result == json.loads(path.read_text())
    for view in ("original", "elevated"):
        assert result["identity"]["views"][view]["total_lost_cells"] == 0
        assert result["frozen_target"]["views"][view]["max_lost_fraction"] == 1
    assert result["identity"]["views"]["original"]["source_visible_samples"] == 2
    assert result["identity"]["views"]["elevated"]["source_visible_samples"] == 5


def test_invalid_candidate_remains_unresolved():
    result = audit(b"bad")
    assert all(row["status"] == "unresolved" for row in result["views"].values())
    with pytest.raises((ValueError, struct.error)):
        freeze_target(b"bad")
