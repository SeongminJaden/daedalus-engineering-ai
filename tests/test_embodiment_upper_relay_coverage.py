import copy
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_upper_relay_coverage as study


def test_coverage_matches_archive_and_leaves_yaw_unknown():
    result = study.audit()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-wall-coverage-upper-relay-v5.json"
    assert result == json.loads(archive.read_bytes())
    decision = result["decisions"]["registered"]["both_at_every_cell"]
    row = decision["designs"]["3.60"]
    assert (row["observed"], row["required"], row["status"]) == (10, 12, "unknown")
    assert decision["selected"] is None
    upper = {s["cell"]: s for s in row["samples"] if s["offset_um"] == 10}
    assert upper["original_relay"]["status"] == "eligible"
    assert upper["original_relay"]["margins"]["requested_nm"] == pytest.approx(.111366447818852)
    assert all(upper[k]["status"] == "unknown" for k in ("yaw_indicator", "yaw_relay"))


def test_reject_changed_relay_trace(monkeypatch):
    pinned = study.io.pinned
    def changed(ref):
        value = pinned(ref)
        if ref == study.RELAY:
            value = copy.deepcopy(value)
            value["result"]["run"]["trace"][-1]["error_m"] += .001
        return value
    monkeypatch.setattr(study.io, "pinned", changed)
    with pytest.raises(ValueError):
        study.audit()
