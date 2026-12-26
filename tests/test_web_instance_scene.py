import json
from pathlib import Path

from scripts import audit_web_instance_scene as study


def test_scene_archive():
    data = json.loads(Path("docs/physical_ai/web-instance-scene-v1.json").read_text())
    assert len(data["geometry"]) == 147
    assert len(data["camera_rows"]) == 27
    assert max(r["max_vertex_error_m"] for r in data["geometry"]) < .2e-6
    assert all(all(k.split("_to_")[0] == k.split("_to_")[1] for k in r["transitions"])
               for r in data["camera_rows"])
    assert max(r["max_paired_depth_error_mm"] or 0 for r in data["camera_rows"]) < .001


def test_fixed_time_grid():
    assert study.TIMES == (0., .5, 1.)


def test_regenerate_scene_archive():
    assert study.audit() == json.loads(Path("docs/physical_ai/web-instance-scene-v1.json").read_text())
