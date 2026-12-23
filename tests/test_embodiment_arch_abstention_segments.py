import json
from collections import Counter
from pathlib import Path

from projects.manipulator import embodiment_arch_abstention_segments as study


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-abstention-segments-v1.json"


def test_endpoint_parity_and_omissions():
    d = json.loads(ARCHIVE.read_bytes())
    load = study.mapping.grid.fixed.load
    origin = load(*study.mapping.PARENT)
    destination = load(study.SOURCE,study.SHA)
    assert len(d["cases"]) == 14
    assert Counter(r["status"] for r in d["omitted"]) == {"issued_no_fallback":4,"ik_unavailable":2}
    for c in d["cases"]:
        a, = [a for a in origin["cases"] if a["design_sha256"]==c["design_sha256"]]
        p, = [p for p in destination["cases"] if p["design_sha256"]==c["design_sha256"]]
        target, = [r for r in p["rows"] if r["target_sha256"]==c["target_sha256"]]
        alternate, = [a for a in target["attempts"] if a["name"]=="elbow_reflected"]
        assert c["samples"][0]["pairs"]==a["seed_stock_pairs"]
        assert c["samples"][-1]["pairs"]==alternate["stock"]["pairs"]
        assert c["start_q_rad"]!=alternate["seed_rad"] and c["end_q_rad"]==alternate["ik"]["retarget_q_rad"]


def test_nested_pair_counts_and_failures():
    d = json.loads(ARCHIVE.read_bytes())
    for c in d["cases"]:
        assert len(c["samples"])==65 and len(c["levels"])==4
        for n,lvl in zip(study.GRIDS,c["levels"],strict=True):
            assert lvl["sample_indices"]==list(range(0,65,64//(n-1)))
            for adjacent,key,m in [(False,"nonadjacent",10),(True,"adjacent",5)]:
                matches = [p for i in lvl["sample_indices"] for p in c["samples"][i]["pairs"] if p["adjacent"]==adjacent]
                assert len(matches)==n*m and Counter(p["status"] for p in matches)==lvl[key]["counts"]
                assert lvl[key]["minimum_distance_mm"]==min(p["distance_mm"] for p in matches)
        assert c["levels"][-1]["nonadjacent"]["nonpositive_sample_indices"]
        assert 64 not in c["levels"][-1]["nonadjacent"]["nonpositive_sample_indices"]


def test_independent_midpoint_geometry():
    d = json.loads(ARCHIVE.read_bytes())
    grid = study.mapping.grid
    route = grid.fixed.load(*grid.base.stock.SOURCE)
    kernel = grid.base.stock.cad.require_kernel()
    for c in (d["cases"][0],d["cases"][-1]):
        arm = grid.fixed.bc._changed_forearm_length(grid.fixed.bc.build_arm(),c["forearm_change_m"])
        arm.tool_offset_m+=route["extension_local_x_m"]
        q = [(x+y)/2 for x,y in zip(c["start_q_rad"],c["end_q_rad"],strict=True)]
        assert grid.approach.contacts(arm,q,kernel)==c["samples"][32]["pairs"]
