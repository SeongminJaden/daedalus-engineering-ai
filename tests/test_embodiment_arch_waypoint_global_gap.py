import json
from collections import Counter
from pathlib import Path

from projects.manipulator import embodiment_arch_waypoint_global_gap as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-waypoint-global-gap-v1.json"


def test_reused_source_rows_and_route_identity():
    data = json.loads(ARCHIVE.read_bytes())
    api = study.local.grid.fixed
    assert api.bc._digest(data["legs"]) == data["legs_sha256"]
    source = api.load(study.local.local.SOURCE, study.local.local.SHA)
    route, = [r for r in source["cases"] if (r["target_sha256"], r["design_sha256"]) ==
              (data["target_sha256"], data["design_sha256"])]
    detour, = [c for c in route["candidates"] if c["via_sha256"] == data["via_sha256"]]
    assert data["q_vertices"] == [route["start_q_rad"], detour["via_rad"], route["end_q_rad"]]
    refined = api.load(study.SOURCE, study.SHA)
    case, = [c for c in refined["cases"] if c["via_sha256"] == data["via_sha256"]
             and c["target_sha256"] == data["target_sha256"] and c["design_sha256"] == data["design_sha256"]]
    def check(row, expected):
        for key in ("pairs", "q_sha256", "fraction"):
            assert row[key] == expected[key]
    for leg, original in enumerate(detour["legs"]):
        for row in original:
            check(data["legs"][leg][4 * row["index"]], row)
    for span in case["spans"]:
        for row in span["rows"]:
            index = row["global_index_512"]
            if index % 2 == 0:
                check(data["legs"][span["leg_index"]][index // 2], row)
    assert data["source_counts"] == {"coarse": 130, "local": 6, "fresh": 378}


def test_whole_route_outcomes():
    data = json.loads(ARCHIVE.read_bytes())
    counts = Counter()
    gaps = []
    for leg, records in enumerate(data["legs"]):
        assert [r["fraction"] for r in records] == [i/256 for i in range(257)]
        for r in records:
            assert len({tuple(p["pair"]) for p in r["pairs"]}) == 15
            for p in r["pairs"]:
                counts[p["adjacent"], p["status"]] += 1
                if not p["adjacent"]:
                    gaps.append((p["distance_mm"], leg, r["index"], p["pair"]))
    assert min(gaps) == (0.31546486, 0, 149, ["base_column", "forearm"])
    assert data["nonadjacent"]["minimum_mm"] == min(gaps)[0] == data["prior_local_minimum_mm"]
    assert counts[False, "positive_gap"] == 5140
    assert counts[True, "positive_material_overlap"] == 1148
    assert counts[True, "touch_or_unresolved"] == 1028
    assert counts[True, "positive_gap"] == 394


def test_independent_cad_inside_and_outside_local_window():
    data = json.loads(ARCHIVE.read_bytes())
    grid = study.local.grid
    arm = grid.fixed.bc._changed_forearm_length(grid.fixed.bc.build_arm(), 0.0)
    arm.tool_offset_m += grid.fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = data["height_mm"]/1000
    assert grid.fixed.bc._digest(arm.model_dump(mode="json")) == data["design_sha256"]
    kernel = grid.base.stock.cad.require_kernel()
    for leg, index in [(0, 149), (0, 81), (1, 129)]:
        left, right = data["q_vertices"][leg:leg+2]
        u = index/256
        q = [(1-u)*a + u*b for a, b in zip(left, right, strict=True)]
        archived = data["legs"][leg][index]
        assert grid.fixed.bc._digest(q) == archived["q_sha256"]
        assert grid.approach.contacts(arm, q, kernel) == archived["pairs"]
