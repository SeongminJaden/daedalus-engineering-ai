import json

import pytest

from scripts.compare_app_landmark_repeatability import audit, controls


def runs():
    from pathlib import Path
    base = json.loads(Path("docs/physical_ai/app-landmarks-synthetic-v1.json").read_bytes())
    result = []
    for i in range(2):
        row = json.loads(json.dumps(base))
        row.update(run_id=str(i), frame_id="world", asset_sha256=dict(source="a"*64, supplied=str(i)*64))
        if i:
            row["landmarks"][-1]["observed"][0] += .002
        result.append(row)
    return result


def test_repeatability_and_control():
    result = controls()
    assert result["pairs"][0]["max_delta_mm"] == pytest.approx(2)
    a, b = runs()
    assert audit([json.dumps(x).encode() for x in (a, b)])["pairs"][0]["max_delta_mm"] == pytest.approx(2)


def test_incompatible_frames_and_reference_rejected():
    a, b = runs()
    b["frame_id"] = "other"
    with pytest.raises(ValueError):
        audit([json.dumps(x).encode() for x in (a, b)])
    b["frame_id"] = a["frame_id"]
    b["landmarks"][-1]["reference"][0] += .001
    with pytest.raises(ValueError):
        audit([json.dumps(x).encode() for x in (a, b)])
