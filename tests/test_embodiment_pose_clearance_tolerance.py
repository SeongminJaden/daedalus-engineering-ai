import json
from pathlib import Path
import pytest
from projects.manipulator import embodiment_pose_clearance_tolerance as m


def test_source_archive_and_distinct_verdicts():
    report=m.evaluate(.01,.002)
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-pose-clearance-tolerance-v1.json"
    assert report==json.loads(path.read_text())
    by={r["height_mm"]:r for r in report["trials"]}
    assert all(c["sufficient_for_all"] for c in by[150.]["cases"])
    short,nominal=by[144.415283203125]["cases"]
    assert short["sufficient_for_all"] and nominal["nominal_pass"] and not nominal["sufficient_for_all"]
    unresolved=[r for r in nominal["checks"] if r["status"]=="unresolved_bound"]
    assert len(unresolved)==1 and unresolved[0]["pair"]==["base_column","forearm"]
    assert any(r["status"]=="nominal_violation" for c in by[144.3695068359375]["cases"] for r in c["checks"])


def test_height_only_changes_base_pair_budget_and_smaller_error_preserves_pass():
    report=m.evaluate(.004,.001)
    for t in report["trials"]:
        for c in t["cases"]:
            for r in c["checks"]:
                assert r["perturbation_allowance_mm"]==pytest.approx(.004 if "base_column" in r["pair"] else .002)
        if t["height_mm"]==144.415283203125:
            assert all(c["sufficient_for_all"] for c in t["cases"])
    for args in ((-1,0),(0,float("nan")),(200,0)):
        with pytest.raises(ValueError):
            m.evaluate(*args)
