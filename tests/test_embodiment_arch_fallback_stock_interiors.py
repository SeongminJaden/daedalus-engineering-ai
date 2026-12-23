import json
from pathlib import Path

from projects.manipulator import embodiment_arch_fallback_stock_interiors as screen

DIRECTORY = Path(__file__).resolve().parents[1] / "docs/physical_ai"
ARCHIVE = DIRECTORY / "embodiment-arch-fallback-stock-interiors-v1.json"


def test_cad_reproduction():
    assert ARCHIVE.read_text() == json.dumps(screen.study(), indent=2, allow_nan=False) + "\n"


def test_interpolation_and_overlap_evidence():
    record = json.loads(ARCHIVE.read_text())
    parent = json.loads((DIRECTORY / screen.SOURCE[0]).read_text())
    rows = record["samples"]
    assert len(rows) == 9
    for end, side in [(0, "before"), (-1, "after")]:
        assert rows[end]["q_sha256"] == parent[side]["q_sha256"]
    for i, row in enumerate(rows):
        assert row["fraction"] == i / 8
        for a, b, q in zip(rows[0]["q_rad"], rows[-1]["q_rad"], row["q_rad"], strict=True):
            assert abs(q - (a + (b - a) * i / 8)) < 1e-14
        assert len({tuple(p["pair"]) for p in row["pairs"]}) == 15
        nonadjacent = [p for p in row["pairs"] if not p["adjacent"]]
        assert len(nonadjacent) == 10
        assert all(p["status"] == "positive_gap" for p in nonadjacent)
        adjacent = [p for p in row["pairs"] if p["adjacent"]]
        assert sum(p["status"] == "touch_or_unresolved" for p in adjacent) == 2
    witness = record["min_nonadjacent"]
    assert (witness["fraction"], witness["pair"], witness["distance_mm"]) == (1., ["base_column", "forearm"], 6.22962923)
    assert len(record["overlaps_at_every_sample"]) == 3
    assert all(p["adjacent"] and p["min_mm3"] > 0 for p in record["overlaps_at_every_sample"])
