import json
import numpy as np
import pytest
from projects.manipulator import embodiment_radial_vertical_stress_refinement as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_exact_baseline_witness_and_integrator_parity():
    d=read()
    p=study.previous.source.paths
    src=p.radial.previous.pinned(study.previous.ARCHIVE,study.SOURCE_SHA)
    coarse=src["run"]
    assert d["coarse"]["trace_sha256"]==study.timing.digest(coarse["trace"])
    arm=p.transfer.wall.section_arm(p.radial.bc._changed_forearm_length(p.radial.bc.build_arm(),-.02),(40,80,3.5))
    witness=d["coarse"]["metrics"]["peaks"]["stress_pa"]
    r=coarse["trace"][witness["tick"]]
    tau=np.array(r["command"]["applied_nm"])
    q,v=map(np.array,(r["q_rad"],r["qd_rad_s"]))
    accel=study.loaded.solve(arm,q,v,tau,2700.)
    beam=study.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    assert witness["side"]=="right"
    assert beam.response(arm,beam.section(arm),(q,v,accel),.125,tau,elbow)["peak_stress_pa"]==witness["stress_pa"]
    eq,ev,stop=study.advance(arm,q,v,tau,256)
    assert stop is None and eq.tolist()==coarse["trace"][r["tick"]+1]["q_rad"]
    assert ev.tolist()==coarse["trace"][r["tick"]+1]["qd_rad_s"]


def test_clocks_and_unrounded_gates():
    d=read()
    f=d["fine"]
    assert d["successor_runs"]==[]
    assert [r["time_s"] for r in f["trace"]]==[i/32 for i in range(49)]
    assert all(f["trace"][0][k]==v for k,v in d["handoff"].items())
    assert { (r["tick"],r["side"]) for r in f["load_samples"] }==({(i,"right") for i in range(48)}|{(i,"left") for i in range(1,49)})
    peak=max(r["stress_pa"] for r in f["load_samples"])
    assert d["stress_excess_pa"]["512"]==peak-100000.
    assert f["checks"]["stress_pa"]==(peak<=100000.)
    assert f["passes"]==all(f["checks"].values())
    assert d["stress_change_pa"]==pytest.approx(d["stress_excess_pa"]["512"]-d["stress_excess_pa"]["256"])


def test_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
