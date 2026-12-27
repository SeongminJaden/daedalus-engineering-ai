import copy
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_upper_yaw_coverage as study


def test_upper_yaw_indicator_updates_only_one_cell():
    result = study.audit()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-wall-coverage-upper-yaw-v6.json"
    assert result == json.loads(archive.read_bytes())
    decision = result["decisions"]["registered"]["both_at_every_cell"]
    row = decision["designs"]["3.60"]
    assert (row["observed"], row["required"], row["status"]) == (11, 12, "unknown")
    assert decision["selected"] is None
    upper = {s["cell"]: s for s in row["samples"] if s["offset_um"] == 10}
    assert upper["yaw_indicator"]["status"] == "eligible" and upper["yaw_relay"]["status"] == "unknown"


def test_changed_yaw_release_rejected(monkeypatch):
    pinned = study.io.pinned
    def changed(ref):
        result = pinned(ref)
        if ref == study.INDICATOR:
            result = copy.deepcopy(result)
            result["release"]["q_rad"][0] += .001
        return result
    monkeypatch.setattr(study.io, "pinned", changed)
    with pytest.raises(ValueError, match="release"):
        study.audit()
