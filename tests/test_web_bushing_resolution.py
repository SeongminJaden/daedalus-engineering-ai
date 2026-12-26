import json
from pathlib import Path

import pytest

from scripts import choose_web_bushing_resolution as choose
from scripts.prepare_animated_slide import parse


def test_resolution_selection_and_export(tmp_path):
    result = choose.audit()
    assert result == json.loads(Path("docs/physical_ai/web-bushing-resolution-v1.json").read_text())
    assert result["selected_grid_m"] == .001
    assert result["options"][-1]["topology_preserved"]
    assert not result["options"][-1]["eligible"]
    record = choose.export_selected(tmp_path)
    source, _ = choose.export.candidate()
    original, data = parse(source)
    output, output_data = parse((tmp_path / "bushing-resolution.glb").read_bytes())
    assert original["nodes"] == output["nodes"]
    assert original["animations"] == output["animations"]
    assert output_data[:len(data)] == data
    assert record["credit_quote"] is None
    with pytest.raises(FileExistsError):
        choose.export_selected(tmp_path)


def test_unregistered_grid_rejected():
    source, _ = choose.export.candidate()
    with pytest.raises(ValueError):
        choose.clustered(source, .01)
