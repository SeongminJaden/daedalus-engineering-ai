import json
from pathlib import Path

from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_waypoint_local_gap as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-waypoint-local-gap-v1.json"


def test_regeneration_and_inherited_pose_identity():
    d = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(d,indent=2,sort_keys=True)+"\n").encode()
    grid = study.roster.single.mapping.grid
    src = grid.fixed.load(study.SOURCE,study.SHA)
    case, = [c for c in src["cases"] if c["design_sha256"]==d["design_sha256"] and c["target_sha256"]==d["target_sha256"]]
    leg, = [c["legs"][0] for c in case["candidates"] if c["via_sha256"]==d["via_sha256"]]
    for r in d["rows"][::8]:
        old=leg[r["global_index_512"]//8]
        assert (r["pairs"],r["q_sha256"])==(old["pairs"],old["q_sha256"])


def test_all_pair_minima_and_grid_witnesses():
    d=json.loads(ARCHIVE.read_bytes())
    assert [l["minimum_nonadjacent"]["minimum_mm"] for l in d["levels"]]==[.58650754,.58650754,.31876446,.31876446]
    assert [l["local_sample_count"] for l in d["levels"]]==[3,5,9,17]
    for l in d["levels"]:
        rows=d["rows"][::512//l["whole_leg_denominator"]]
        assert len(l["pairs"])==15
        for j,p in enumerate(l["pairs"]):
            vals={r["global_index_512"]:r["pairs"][j]["distance_mm"] for r in rows}
            assert p["witness_indices_512"]==[i for i,v in vals.items() if v==min(vals.values())]
            assert p["minimum_mm"]==min(vals.values())


def test_direct_reversed_brep_distance_at_witness_and_neighbors():
    d=json.loads(ARCHIVE.read_bytes())
    grid=study.roster.single.mapping.grid
    cad=grid.approach.cad
    kernel=cad.require_kernel()
    arm=grid.fixed.bc.build_arm()
    arm.tool_offset_m+=grid.fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m=study.roster.single.resized.HEIGHT/1000
    for j in (297,298,299,304):
        r=next(r for r in d["rows"] if r["global_index_512"]==j)
        q=[a+(b-a)*j/512 for a,b in zip(d["start_q_rad"],d["via_rad"],strict=True)]
        frames=forward_kinematics(arm,q).link_transforms
        names=["base_column","forearm"] if j!=304 else ["wrist_roll_body","tool_flange"]
        solids=[]
        for name in reversed(names):
            link=arm.link(name)
            s=link.genome.section
            solid=cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True)
            solids.append(cad._place(solid,frames[name],kernel))
        archive_pair=next(p for p in r["pairs"] if p["pair"]==names)
        actual=cad.measure(*solids)
        assert all(actual[k]==archive_pair[k] for k in actual)
