import json
from pathlib import Path

import pytest
from scripts import screen_web_transform_hierarchy as study


def test_hierarchy_and_bake_reproduce():
    report = study.audit()
    assert report == json.loads(Path("docs/physical_ai/web-transform-hierarchy-v1.json").read_text())
    approximate, baked = report["rows"]
    assert report["dropped_shear_norm"] > .03
    assert approximate["max_radial_error_mm"] > .2
    assert baked["max_radial_error_mm"] < .0001
    assert approximate["radial_samples"] == baked["radial_samples"] == 48


def test_unknown_mode_rejected():
    with pytest.raises(ValueError, match="Unknown"):
        study.variant(b"", "unknown")


def test_export_is_exclusive(tmp_path):
    target = tmp_path / "hierarchy.glb"
    receipt = study.export(target)
    assert receipt["submitted"] is False
    assert target.stat().st_size == receipt["bytes"]
    with pytest.raises(FileExistsError):
        study.export(target)
