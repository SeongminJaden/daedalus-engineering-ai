import json
import pytest
from projects.manipulator import embodiment_demo_pose_frontier as m


def test_byte_regeneration_and_independent_dominance():
    report=m.study()
    path=m.wall.base.tracking.parent.source.DATA/"embodiment-demo-pose-frontier-v1.json"
    assert path.read_bytes()==(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    for g in report["groups"]:
        rows=g["candidates"]
        assert len(rows)==10 and all(not r["exclusions"] for r in rows)
        for r in rows:
            def dominates(s):
                differences=[p-q for p,q in zip(s["objective_values"],r["objective_values"],strict=True)]
                return max(differences)<=0 and min(differences)<0
            assert set(r["dominated_by"])=={s["design_sha256"] for s in rows if dominates(s)}
        assert {(r["change_m"],r["wall_mm"]) for r in rows if r["design_sha256"] in g["nondominated_designs"]}=={
            (-.02,w) for w in [3,3.4,3.5,3.6,4]}
        assert all(len(r["source_files"])==2 for r in rows if r["wall_mm"]==3.5)


def test_ties_and_incomplete_case_exclusion():
    src=m.wall.payload.load(m.mid.SOURCE,m.mid.SHA)
    c=src["cases"][0]
    partial=m.summarize(dict(c,knot_checks=c["knot_checks"][:-1],by_mass_kg={}),0.)
    assert set(partial["exclusions"])=={"incomplete_accepted_pose_knots","incomplete_interval_samples","missing_or_invalid_objectives"}
    tied=[dict(design_sha256=k,objective_values=[1.,2.,3.,4.]) for k in ("A","B")]
    assert m.rank([*tied,partial])==["A","B"] and partial["dominated_by"] is None


def test_duplicate_midwall_mismatch_rejected(monkeypatch):
    load=m.wall.payload.load
    def corrupt(name,sha):
        d=load(name,sha)
        if name==m.TOL_SOURCE:
            d["designs"][0]["cases"][1]["source_joint_records_sha256"]="different"
        return d
    monkeypatch.setattr(m.wall.payload,"load",corrupt)
    with pytest.raises(ValueError,match="middle-wall"):
        m.study()
