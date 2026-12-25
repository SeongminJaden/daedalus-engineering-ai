import json
from pathlib import Path

import numpy as np
import pytest

from scripts.check_complex_workcell_motion_visibility import audit, first_hit


def test_first_hit_is_double_sided_and_nearest():
    a = [[-1,-1,2],[1,-1,2],[0,1,2]]
    b = [[-1,-1,1],[0,1,1],[1,-1,1]]
    distance, index = first_hit(np.array([a,b]), [0,0,0], [0,0,1], with_index=True)
    assert distance == pytest.approx(1) and index == 1
    assert np.isinf(first_hit(np.array([a,b]), [3,0,0], [0,0,1]))
    with pytest.raises(ValueError, match="unit"):
        first_hit(np.array([a,b]), [0,0,0], [0,0,2])


def test_registered_center_rays_and_stagger():
    report = audit()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/complex-workcell-motion-visibility-v1.json"
    assert json.loads(path.read_text()) == report
    rows = report["rows"]
    assert len(rows) == 14
    for name in ("pin-00-0","pin-01-0"):
        assert sum(r["center_ray_occluded"] for r in rows if r["node"]==name) == 5
    first = next(r for r in rows if r["time_s"]==.25 and r["node"]=="pin-00-0")
    second = next(r for r in rows if r["time_s"]==.25 and r["node"]=="pin-01-0")
    assert not first["center_ray_occluded"] and second["center_ray_occluded"]


def test_bounded_camera_comparison():
    from scripts.check_complex_workcell_motion_visibility import compare_views
    report = compare_views()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/complex-workcell-motion-views-v1.json"
    assert json.loads(path.read_text()) == report
    assert report["best_minimum_clear_sample_views"] == ["elevated"]
    assert report["views"]["elevated"]["clear_samples_by_pin"] == {"pin-00-0":3,"pin-01-0":3}
