from copy import deepcopy
import json
from pathlib import Path

import pytest

from scripts.summarize_web_camera_retention import metrics, summarize

PATH = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-joint-visibility-controls-v1.json"


def test_identity_and_missing_pin_are_distinguished():
    controls = json.loads(PATH.read_text())
    identity = summarize(controls["identity"])
    assert all(v["recall"] == v["precision"] == v["intersection_over_union"] == 1
               for v in identity["by_view"].values())
    missing = summarize(controls["omitted_second_pin"])
    assert all(v["lost_cells"] > 0 and v["recall"] < 1 for v in missing["by_view"].values())
    assert metrics([dict(source_cells=0, supplied_cells=0, retained_cells=0)])["recall"] is None


def test_rejects_incomplete_and_inconsistent_counts():
    source = json.loads(PATH.read_text())["identity"]
    broken = deepcopy(source)
    broken["rows"].pop()
    with pytest.raises(ValueError, match="Incomplete"):
        summarize(broken)
    broken = deepcopy(source)
    broken["rows"][0]["retained_cells"] += 1
    with pytest.raises(ValueError, match="counts"):
        summarize(broken)
