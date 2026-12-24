import json
from pathlib import Path

from projects.manipulator import embodiment_arch_waypoint_gap_roster as study

ARCHIVE = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-arch-waypoint-gap-roster-v1.json"


def test_roster_control_and_all_sample_levels():
    d=json.loads(ARCHIVE.read_bytes())
    control=study.grid.fixed.load(study.CONTROL,study.CONTROL_SHA)
    assert len(d["cases"])==28 and len(d["coarse_failures"])==28
    reused,=[c for c in d["cases"] if c["reused_control"]]
    assert reused["spans"][0]["rows"]==control["rows"] and reused["spans"][0]["levels"]==control["levels"]
    for c in d["cases"]:
        for s in c["spans"]:
            for l in s["levels"]:
                rows=[r for r in s["rows"] if r["global_index_512"]%(512//l["whole_leg_denominator"])==0]
                assert len(rows)==l["local_sample_count"] and all(len(r["pairs"])==15 for r in rows)
                assert l["minimum_nonadjacent"]["minimum_mm"]==min(p["distance_mm"] for r in rows for p in r["pairs"] if not p["adjacent"])
        assert c["local_minimum_mm"]<=c["coarse_witnesses"][0]["distance_mm"]


def test_tied_overlapping_and_clipped_windows():
    spans=study.neighborhoods([dict(leg=0,index=0),dict(leg=0,index=1),dict(leg=1,index=64)])
    assert spans=={0:list(range(17)),1:list(range(504,513))}
    pair={"pair":["a","b"],"adjacent":False,"distance_mm":1.}
    legs=[[dict(index=0,pairs=[pair,pair])],[dict(index=1,pairs=[pair])]]
    assert len(study.witnesses(legs))==3


def test_independent_new_minimum_cad():
    d=json.loads(ARCHIVE.read_bytes())
    src=study.grid.fixed.load(study.local.SOURCE,study.local.SHA)
    for change in (-.02,0.):
        c=min((c for c in d["cases"] if c["forearm_change_m"]==change and not c["reused_control"]),key=lambda c:c["local_minimum_mm"])
        route,=[r for r in src["cases"] if r["design_sha256"]==c["design_sha256"] and r["target_sha256"]==c["target_sha256"]]
        via,=[t for t in route["candidates"] if t["via_sha256"]==c["via_sha256"]]
        arm=study.grid.fixed.bc._changed_forearm_length(study.grid.fixed.bc.build_arm(),change)
        arm.tool_offset_m+=study.grid.fixed.load(*study.grid.base.stock.SOURCE)["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m=src["candidate_height_mm"]/1000
        span=next(s for s in c["spans"] if s["levels"][-1]["minimum_nonadjacent"]["minimum_mm"]==c["local_minimum_mm"])
        idx=span["levels"][-1]["minimum_nonadjacent"]["witness_indices_512"][0]
        a,b=(route["start_q_rad"],via["via_rad"]) if span["leg_index"]==0 else (via["via_rad"],route["end_q_rad"])
        q=[(1-idx/512)*x+idx/512*y for x,y in zip(a,b,strict=True)]
        row=next(r for r in span["rows"] if r["global_index_512"]==idx)
        assert study.grid.approach.contacts(arm,q,study.grid.base.stock.cad.require_kernel())==row["pairs"]
