import json
from pathlib import Path

import pytest

from scripts import screen_web_channel_topology as study


def test_placement_and_open_pin_control():
    report = study.audit()
    assert report == json.loads(Path("docs/physical_ai/web-channel-topology-v1.json").read_text())
    assert report["node_count"] == 147
    assert report["placement_changes"] == {}
    assert set(report["open_pin_changes"]) == {study.PIN}
    pin = report["open_pin_changes"][study.PIN]
    assert pin["source"]["boundary_edges"] == 0
    assert pin["supplied"]["boundary_edges"] == 3
    assert pin["source"]["components"] == pin["supplied"]["components"] == 1


def test_inventory_mismatch_is_unresolved():
    with pytest.raises(ValueError, match="inventory"):
        study.differences({"a": {}}, {"b": {}})
