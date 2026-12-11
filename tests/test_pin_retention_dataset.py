import json
from pathlib import Path

import pytest

from scripts.export_pin_retention_dataset import records

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_site_labels_are_computed_from_sections_and_require_matching_geometry():
    depth = json.loads((DATA / "workcell-web-400-pin-bank-depth.json").read_text())
    sections = json.loads((DATA / "workcell-web-400-pins.json").read_text())
    for row in depth["sites"]:
        row["section_trace_at_three_stations"] = True
    rows = records(depth, sections)
    assert rows == [json.loads(line) for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    assert len(rows) == 48 and sum(row["retained_at_three_sections"] for row in rows) == 4
    sections["export"]["sha256"] = "different"
    with pytest.raises(ValueError, match="Different export"):
        records(depth, sections)
