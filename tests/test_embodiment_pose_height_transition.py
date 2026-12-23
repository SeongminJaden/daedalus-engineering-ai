import json
from pathlib import Path
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_pose_height_transition as m


def test_archive_and_all_witnesses_at_local_transition():
    r=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-pose-height-transition-v1.json"
    assert r==json.loads(path.read_text())
    by_height={t["height_mm"]:t for t in r["trials"]}
    lo,hi=r["observed_fail_mm"],r["observed_pass_mm"]
    assert 0<hi-lo<=.05
    assert not by_height[lo]["passes"] and by_height[hi]["passes"]
    for t in r["trials"]:
        for c in t["cases"]:
            checks=c["checks"]
            assert len({(x["pose_target_id"],tuple(x["pair"])) for x in checks})==30
            assert c["passed_count"]==sum(x["status"]=="positive_gap" and x["distance_mm"]>=1 and
                                          x["common_volume_mm3"]==0 for x in checks)
        assert t["cases"][0]["passed_count"]==30
