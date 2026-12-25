import json
from pathlib import Path

import numpy as np
import pytest

from scripts import app_gripper_aperture as gripper


def test_aperture_controls_and_archive():
    result = gripper.controls()
    assert all(r["status"] == "within_screen" for r in result["identity"]["sections"])
    assert all(r["status"] == "outside_screen" for r in result["closed"]["sections"])
    assert all(np.isclose(r["error_mm"], 1) for r in result["closed"]["sections"])
    assert json.loads(Path("docs/physical_ai/app-gripper-aperture-control-v1.json").read_bytes()) == result


def test_tooth_and_intertooth_apertures_differ():
    rows = gripper.apertures(gripper.fixture())
    assert {round(r["gap_mm"]) for r in rows} == {38, 42}


def test_invalid_displacement():
    with pytest.raises(ValueError):
        gripper.fixture(float("nan"))


def test_missing_jaw_is_unresolved():
    import io
    import trimesh
    scene = trimesh.load_scene(io.BytesIO(gripper.fixture()), file_type="glb")
    scene.delete_geometry("jaw-left")
    result = gripper.compare(scene.export(file_type="glb"))
    assert all(r["status"] == "unresolved" for r in result["sections"])


def test_missing_tooth_is_localized():
    rows = gripper.controls()["missing_tooth"]["sections"]
    failed = [r for r in rows if r["status"] == "outside_screen"]
    assert len(failed) == 1
    assert failed[0]["y_m"] == gripper.TEETH[2]
    assert np.isclose(failed[0]["error_mm"], 2)
