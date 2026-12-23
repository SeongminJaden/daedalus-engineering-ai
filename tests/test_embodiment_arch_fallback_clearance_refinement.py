import json
from pathlib import Path

from projects.manipulator import embodiment_arch_fallback_clearance_refinement as screen

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-fallback-clearance-refinement-v1.json"


def test_reproduction():
    assert ARCHIVE.read_text() == json.dumps(screen.study(), indent=2, allow_nan=False) + "\n"


def test_nested_schedules_and_clearance_status():
    data = json.loads(ARCHIVE.read_text())
    levels = data["schedule"]
    assert [row["intervals"] for row in levels] == [8, 16, 32, 64]
    for coarse, fine in zip(levels, levels[1:]):
        assert [fine["pose_hashes"][i] for i in range(0, len(fine["pose_hashes"]), 2)] == coarse["pose_hashes"]
    assert all(row["nonpositive_count"] == 0 for row in levels)
    assert all(row["nonadjacent_status_counts"] == {"positive_gap": 10 * row["pose_count"]} for row in levels)
    assert [row["min_nonadjacent"]["pair"] for row in levels] == [["base_column", "forearm"]] * 4
    assert all(a["min_nonadjacent"]["distance_mm"] >= b["min_nonadjacent"]["distance_mm"]
               for a, b in zip(levels, levels[1:]))
