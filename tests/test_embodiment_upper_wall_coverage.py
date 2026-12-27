import json
from pathlib import Path

from projects.manipulator import embodiment_upper_wall_coverage as study


def test_archived_coverage_and_selection():
    result = study.audit()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-wall-coverage-upper-v4.json"
    assert result == json.loads(archive.read_bytes())
    decision = result["decisions"]["registered"]["both_at_every_cell"]
    row = decision["designs"]["3.60"]
    assert (row["observed"], row["required"], row["status"]) == (9, 12, "unknown")
    assert decision["selected"] is None
    upper = {s["cell"]: s for s in row["samples"] if s["offset_um"] == 10}
    assert upper["original_indicator"]["status"] == "eligible"
    assert all(upper[k]["status"] == "unknown" for k in ("original_relay", "yaw_indicator", "yaw_relay"))
