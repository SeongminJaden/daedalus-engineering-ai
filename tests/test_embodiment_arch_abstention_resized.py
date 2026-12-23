import json
from collections import Counter
from pathlib import Path

from projects.manipulator import embodiment_arch_abstention_resized as study


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-abstention-resized-v1.json"


def test_route_pairing_and_unchanged_stock_pairs():
    r = json.loads(ARCHIVE.read_bytes())
    old = study.mapping.grid.fixed.load(study.SOURCE,study.SHA)
    assert len(r["cases"])==14 and r["original_omitted_controls"]==old["omitted"]
    for c,b in zip(r["cases"],old["cases"],strict=True):
        assert c["original_design_sha256"] == b["design_sha256"] != c["design_sha256"]
        assert c["ik"]["retarget_q_rad"] == b["end_q_rad"]
        assert c["original_levels"] == b["levels"]
        assert len(c["samples"])==65
        for sample,control in zip(c["samples"],b["samples"],strict=True):
            assert sample["q_sha256"] == control["q_sha256"]
            assert [p for p in sample["pairs"] if "base_column" not in p["pair"]] == [
                p for p in control["pairs"] if "base_column" not in p["pair"]]


def test_all_pair_classes_and_nested_grids():
    cases = json.loads(ARCHIVE.read_bytes())["cases"]
    assert [sum(not c["levels"][i]["nonadjacent"]["nonpositive_sample_indices"] for c in cases)
            for i in range(4)] == [14,7,7,1]
    clear, = [c for c in cases if c["status"]=="all_sampled_nonadjacent_gaps_positive"]
    assert (clear["forearm_change_m"],clear["name"])==(-.02,"x+6_z+6")
    for c in cases:
        assert c["gate"] == "abstained" and c["ik"]["position_status"]=="reached"
        for lvl in c["levels"]:
            step = 64//(lvl["points"]-1)
            for key,adj in (("nonadjacent",False),("adjacent",True)):
                p = [p for s in c["samples"][::step] for p in s["pairs"] if p["adjacent"]==adj]
                assert Counter(v["status"] for v in p)==lvl[key]["counts"]
                assert min(v["distance_mm"] for v in p)==lvl[key]["minimum_distance_mm"]
                assert len(p)==lvl["points"]*(5 if adj else 10)


def test_reproduce_a_resized_interior_geometry():
    c = json.loads(ARCHIVE.read_bytes())["cases"][0]
    grid = study.mapping.grid
    seed, = [s for s in grid.fixed.load(*study.mapping.SOURCE)["cases"] if s["design_sha256"]==c["design_sha256"]]
    arm = grid.fixed.bc._changed_forearm_length(grid.fixed.bc.build_arm(),c["forearm_change_m"])
    arm.tool_offset_m += grid.fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = study.HEIGHT/1000
    q = [(a+b)/2 for a,b in zip(seed["seed_rad"],c["ik"]["retarget_q_rad"],strict=True)]
    assert grid.fixed.bc._digest(q)==c["samples"][32]["q_sha256"]
    assert grid.approach.contacts(arm,q,grid.base.stock.cad.require_kernel())==c["samples"][32]["pairs"]
