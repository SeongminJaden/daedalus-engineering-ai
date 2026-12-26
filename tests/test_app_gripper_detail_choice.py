import json
from pathlib import Path

import pytest

from scripts import choose_app_gripper_detail as choice


def test_detail_choice_and_local_export(tmp_path):
    data = choice.audit()
    assert data == json.loads(Path("docs/physical_ai/app-gripper-detail-choice-v1.json").read_text())
    assert data["selected_level"] == 2
    selected = data["options"][2]
    assert selected["triangles"] == 2880 and selected["functional_pass"]
    assert data["options"][3]["triangles"] == 4 * selected["triangles"]
    record = choice.export_selected(tmp_path)
    assert record["credit_quote"] is None
    assert choice.aperture.digest((tmp_path / "gripper-detail.glb").read_bytes()) == selected["sha256"]
    with pytest.raises(FileExistsError):
        choice.export_selected(tmp_path)


def test_unregistered_level_rejected():
    with pytest.raises(ValueError):
        choice.variant(4)
