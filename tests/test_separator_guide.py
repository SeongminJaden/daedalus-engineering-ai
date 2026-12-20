from io import BytesIO
import json

import pytest
import trimesh

from scripts.separator_guide import DATA, control, study


def test_local_shift_cannot_be_removed_by_one_adjustment():
    result = study(control())
    assert json.loads(json.dumps(result)) == json.loads((DATA/"separator-guide-control-v1.json").read_bytes())
    assert result["centered_required_mm"] == pytest.approx(6,abs=.00001)
    assert result["fixed_required_mm"] == pytest.approx(7.2,abs=.00001)
    assert result["shared_optimal_offset_mm"] == pytest.approx(-.3,abs=.00001)
    assert result["shared_required_mm"] == pytest.approx(6.6,abs=.00001)
    assert result["bottom"]["cable"] == "cable-4"
    for row in result["openings"]:
        assert not row["common_offset_feasible"]
        assert row["additional_fixed"] == row["fixed_blocked"] > 0


def test_shared_translation_recovers_full_width():
    scene = trimesh.load_scene(BytesIO((DATA/"jacket-separator-001.glb").read_bytes()),
                               file_type="glb",process=False)
    scene.apply_translation([0,0,.0004])
    r = study(scene.export(file_type="glb"))
    assert r["shared_optimal_offset_mm"] == pytest.approx(.4,abs=.00001)
    assert r["shared_required_mm"] == pytest.approx(6,abs=.00001)
    assert r["fixed_required_mm"] == pytest.approx(6.8,abs=.00001)
    for row in r["openings"]:
        assert row["fixed_blocked"] == 460 and row["centered_blocked"] == 0
        assert row["common_offset_feasible"]
        assert row["common_offset_min_mm"] <= .4 <= row["common_offset_max_mm"]
