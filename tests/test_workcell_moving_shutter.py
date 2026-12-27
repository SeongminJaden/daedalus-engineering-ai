import json
from pathlib import Path

from scripts import study_workcell_moving_shutter as study


def test_moving_shutter_has_time_specific_visibility():
    report = study.audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/moving-shutter-v1.json"
    assert json.loads(json.dumps(report)) == json.loads(path.read_text())
    rows = {(r["time_s"], r["view"]): r for r in report["rows"]}
    middle = rows[.5, "elevated"]
    before = rows[.25, "elevated"]
    assert middle["new_occlusion"] == 25
    assert before["new_occlusion"] == 0 and before["fixed_occluded"] == 25
    assert all(r["target_miss"] + r["baseline_visible"] + r["baseline_occluded"] == 25
               for r in rows.values())


def test_local_plan_does_not_authorize_a_job():
    plan = study.plan()
    assert not plan["historical_exact_jobs"]
    assert not plan["archived_scene_check"]["matching_jobs"]
    assert not plan["live_jobs_verified"] and not plan["submission_authorized"]
