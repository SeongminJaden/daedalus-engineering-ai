import pytest
from projects.manipulator import embodiment_ak70_length_tolerance as study


def test_dimension_mass_wrist_and_inertia():
    nom=study.io.pinned(study.loaded.source.AK70)
    sim=study.loaded.enc.cam.seq.prior.static.dowel.sim
    geo,bc=sim.source.transfer.wall,sim.source.radial.bc
    center,cp,cm=study.baseline.short.intervention.design_pair(geo,bc,nom)
    dm=nom["catalog_parts"]["candidate"]["mass_kg"]
    for offset in study.OFFSETS_M:
        arm,p,m=study.variant(geo,bc,center,offset,dm)
        assert arm.link("forearm").length_m==pytest.approx(center.link("forearm").length_m+offset)
        assert (m-dm)/(cm-dm)==pytest.approx(p["beam"]["length_m"]/cp["beam"]["length_m"])
        assert p["design_sha256"]!=cp["design_sha256"]
    with pytest.raises(ValueError):
        study.variant(geo,bc,center,.002,dm)


def test_failed_ik_blocks_both_samples_without_substitution(monkeypatch):
    seen=[]
    def ik(arm,goal,seed,*settings):
        seen.append((arm.link("forearm").length_m,tuple(goal)))
        return dict(position_status="unreachable",within_joint_limits=False)
    monkeypatch.setattr(study.loaded.enc.cam.seq.prior.static.dowel.sim.source.radial.bc,"solve_position",ik)
    monkeypatch.setattr(study.loaded.cube.adapter,"predict",lambda *a:pytest.fail("blocked policy"))
    r=study.report()
    assert len(seen)==2 and seen[0][1]==seen[1][1]
    assert seen[1][0]-seen[0][0]==pytest.approx(.002)
    for sample in r["samples"]:
        assert sample["release"] is None and not sample["commissioning"]
        assert all(row["status"]=="blocked_commissioning" and row["run"] is None for row in sample["tasks"].values())
