import json
import os
from pathlib import Path

import pytest

from scripts import review_workcell_camera_receipt as review
from scripts.study_workcell_camera_timing import audit


def test_delayed_target_is_hidden_on_shared_plateau():
    path = os.getenv("WORKCELL_TIMING_REPORT")
    result = json.loads(Path(path).read_text()) if path else audit()
    active, plateau = result["frames"]
    assert (active["time_s"], plateau["time_s"]) == (.5, .75)
    assert all(f["source_sha256"] == result["source_sha256"] and
               f["output_sha256"] == result["delayed_sha256"] for f in result["frames"])
    def target_rows(frame):
        return [r for r in frame["rows"] if r["target"] == result["delayed_target"]]
    assert len(target_rows(active)) == len(target_rows(plateau)) == 2
    assert all(r["lost_cells"] == r["source_cells"] > 0 for r in target_rows(active))
    assert all(r["retained_cells"] == r["source_cells"] > 0 and r["max_paired_depth_error_mm"] == 0
               for r in target_rows(plateau))


@pytest.mark.parametrize("time", [-.1, 1.1, float("nan"), float("inf"), True])
def test_invalid_clip_time(time):
    with pytest.raises(ValueError, match="Time"):
        review.measure(b"", time)
