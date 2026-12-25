import json
import pytest
from projects.manipulator import embodiment_shim_tab_transfer as study


def test_regeneration_uses_frozen_weights(monkeypatch):
    def forbidden(*args):
        pytest.fail("No fitting on evaluation")
    monkeypatch.setattr(study.axis,"fit",forbidden)
    monkeypatch.setattr(study.axis.learned,"fit",forbidden)
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_paired_protocol_denominator_and_episode_identity():
    d=json.loads(study.ARCHIVE.read_text())
    assert d["goals_world_m"]=={"tab_a":[.4384,.1877,.0283],"tab_b":[.4626,.1712,.0124]}
    common,own="matched_3.5mm_release","own_commissioned"
    thin,thick=(d["cases"][w] for w in ("3.5","4.0"))
    assert thin[common]["start_sha256"]==thick[common]["start_sha256"]!=thick[own]["start_sha256"]
    assert thin[own]["episodes"]==thin[common]["episodes"]
    assert len(d["episodes"])==6
    for designs in d["cases"].values():
        for p in designs.values():
            rows=[d["episodes"][i] for i in p["episodes"]]
            assert p["required"]==len(rows)==2
            assert all(study.source.digest(r["start"])==p["start_sha256"] for r in rows)
            assert p["passes"]==sum(r["status"]=="passed" for r in rows)
    for r in d["episodes"].values():
        if r["decision"]["command_m"] is None:
            assert r["status"]=="abstained" and r["ik"] is r["run"] is None
        else:
            assert r["ik_seed_rad"]==r["start"]["q_rad"]
            if r["status"]=="passed":
                assert all(r["run"]["checks"].values())


def test_disjointness_guard_refuses_authored_or_translated_training_target():
    goal=study.SITES["tab_a"]
    with pytest.raises(ValueError,match="Overlapping"):
        study.axis.edge.reject_overlap(goal,[0.,0.,0.],([goal],[]))
    with pytest.raises(ValueError,match="Overlapping"):
        study.axis.edge.reject_overlap([.41,.2,.3],[.4,.2,.3],([],[[.01,0.,0.]]))
