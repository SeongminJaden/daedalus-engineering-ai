import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_detour_insert_clearance as model


def test_three_disjoint_interiors_preserve_channel_volume_and_span():
    for end, expected_x in (("elbow", -.04), ("wrist", .04)):
        walls = dict(model.components((np.zeros(3), np.eye(3), np.array([.05,.05,.035])),
                                      97., [56.,18.,1.5], 20., end))
        assert len(walls) == 3
        assert all(w[0][0] == pytest.approx(expected_x) for w in walls.values())
        assert sum(8*np.prod(w[2]) for w in walls.values()) == pytest.approx(.02*(.056*.018-.053*.0165))
        web, _, half = walls["web"]
        assert web[1] - half[1] == pytest.approx(-.0485)
        for side in ("negative_z_side", "positive_z_side"):
            c, _, h = walls[side]
            assert c[1] - h[1] == pytest.approx(web[1] + half[1])


def test_replay_retains_skips_and_all_pose_classifications():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-insert-clearance-v1.json"
    result = model.study()
    assert result == json.loads(path.read_text())
    rows = [r for r in result["rows"] if r["samples_by_case"]]
    assert len(rows) == 4 and len(result["rows"]) == 9
    for r in rows:
        for both in r["samples_by_case"].values():
            for end in both.values():
                assert sum(end["pose_counts"].values()) == 711
                assert all(sum(w["counts"].values()) == 711 for w in end["components"].values())
