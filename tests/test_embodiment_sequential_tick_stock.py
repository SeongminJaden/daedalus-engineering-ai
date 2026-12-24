import hashlib
import json
from core.assembly import forward_kinematics
import pytest
from projects.manipulator import embodiment_sequential_tick_stock as study

ARCHIVE=study.ENDPOINT_PATH.with_name("embodiment-sequential-tick-stock-v1.json")


def test_all_clocks_sources_and_endpoint_parity():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="7efcba0e42deee1044fae2152769fb96bd4fdc9964c2158345b836eff419ee48"
    result=json.loads(raw)
    pinned=study.parent.dynamics.paired.bundle.pinned
    replay=pinned(study.parent.REPLAY_PATH,study.parent.REPLAY_SHA)
    case=next(r for r in replay["runs"] if r["design"]=="short" and r["route"]=="lateral_approach")
    ends=pinned(study.ENDPOINT_PATH,study.ENDPOINT_SHA)
    assert len(result["rows"])==41
    for tick,r in enumerate(result["rows"]):
        assert r["tick"]==tick and r["time_s"]==tick/32
        assert len({tuple(p["pair"]) for p in r["pairs"]})==10
        assert all(not p["adjacent"] for p in r["pairs"])
        assert len(r["sources"])==(2 if tick==20 else 1)
        for src in r["sources"]:
            saved=case["rows"][src["leg"]]["run"]["trace"][src["leg_tick"]]
            assert src["trace_row_sha256"]==study.parent.digest(saved)
            assert r["q_rad"]==saved["q_rad"]
        if tick in (0,20,40):
            assert r["pairs"]==[p for p in ends["states"][r["state_id"]]["pairs"] if not p["adjacent"]]


def test_independent_critical_pair():
    rows=json.loads(ARCHIVE.read_bytes())["rows"]
    # Prioritize a positive-volume interference; otherwise use the smallest gap.
    _,_,r,p=min((p["distance_mm"],-p["common_volume_mm3"],r["tick"],p)
                for r in rows for p in r["pairs"])
    arm=study.parent.stock._changed_forearm_length(study.parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    fk=forward_kinematics(arm,rows[r]["q_rad"])
    cad=study.parent.stock.geometry.cad
    kernel=cad.require_kernel()
    solids=[]
    for n in p["pair"]:
        link=arm.link(n)
        s=link.genome.section
        blank=cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True)
        solids.append(cad._place(blank,fk.link_transforms[n],kernel))
    assert solids[0].distance_to(solids[1])==pytest.approx(p["distance_mm"],abs=1e-8)
    if p["common_volume_mm3"]>0:
        assert (solids[0]&solids[1]).volume==pytest.approx(p["common_volume_mm3"],abs=1e-6)
