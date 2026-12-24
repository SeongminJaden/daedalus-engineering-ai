import json
from pathlib import Path

from projects.manipulator import embodiment_arch_abstention_waypoint_roster as study


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-abstention-waypoint-roster-v1.json"


def test_reused_control_and_original_endpoints():
    load = study.single.mapping.grid.fixed.load
    data = json.loads(ARCHIVE.read_bytes())
    ctrl = load(study.SOURCE,study.SHA)
    straight = load(study.single.SOURCE,study.single.SHA)
    assert data["original_omitted_controls"]==straight["original_omitted_controls"]
    assert len(data["cases"])==14
    matching, = [c for c in data["cases"] if (c["design_sha256"],c["target_sha256"])==(ctrl["design_sha256"],ctrl["target_sha256"])]
    assert matching["candidates"]==ctrl["candidates"]
    for c,s in zip(data["cases"],straight["cases"],strict=True):
        assert c["gate"]==s["gate"]=="abstained" and c["target_sha256"]==s["target_sha256"]
        assert len(c["candidates"])==4
        for t in c["candidates"]:
            assert t["legs"][0][0]==s["samples"][0] and t["legs"][-1][-1]==s["samples"][-1]
            assert t["legs"][0][-1]["pairs"]==t["legs"][-1][0]["pairs"]


def test_fine_and_nested_pair_verdicts():
    data = json.loads(ARCHIVE.read_bytes())
    for summary in data["summaries"]:
        passed = []
        for c in data["cases"]:
            if c["forearm_change_m"]!=summary["forearm_change_m"]:
                continue
            for candidate in c["candidates"]:
                for lvl in candidate["levels"]:
                    stride = 64//(lvl["points_per_leg"]-1)
                    pairs = [p for leg in candidate["legs"] for s in leg[::stride] for p in s["pairs"]]
                    assert len(pairs)==30*lvl["points_per_leg"]
                    assert lvl["passes"] == all(p["status"]=="positive_gap" for p in pairs if not p["adjacent"])
                if candidate["levels"][-1]["passes"]:
                    passed.append(min(p["distance_mm"] for leg in candidate["legs"] for s in leg
                                      for p in s["pairs"] if not p["adjacent"]))
        assert summary["passed"]==len(passed) and summary["minimum_among_passing_mm"]==min(passed)


def test_independent_new_interior_on_both_arms():
    d = json.loads(ARCHIVE.read_bytes())
    grid = study.single.mapping.grid
    route = grid.fixed.load(*grid.base.stock.SOURCE)
    kernel = grid.base.stock.cad.require_kernel()
    for change in (-.02,0.):
        case, = [c for c in d["cases"] if c["name"]=="x+6_z+6" and c["forearm_change_m"]==change]
        arm = grid.fixed.bc._changed_forearm_length(grid.fixed.bc.build_arm(),change)
        arm.tool_offset_m+=route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m=d["candidate_height_mm"]/1000
        candidate=case["candidates"][-1]
        q=[(x+y)/2 for x,y in zip(case["start_q_rad"],candidate["via_rad"],strict=True)]
        assert grid.approach.contacts(arm,q,kernel)==candidate["legs"][0][32]["pairs"]
