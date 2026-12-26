import json
import numpy as np
from projects.manipulator import embodiment_stepped_thin_plant as m


def test_exact_regeneration():
    assert (json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==m.ARCHIVE.read_bytes()


def test_exact_nominal_control_and_references():
    d=json.loads(m.ARCHIVE.read_bytes())
    h=m.source.radial.previous.pinned(m.paired.heavy.ARCHIVE,d["donor_sha256"])
    cases=d["cases"]
    mark=h["cases"]["4.0"]["marks"][d["site"]]
    assert mark["run"]==cases["4.0"]["run"]
    assert mark["run"]["stress_pa"]==max(r["run"]["stress_pa"] for r in h["cases"]["4.0"]["marks"])
    old,new=(cases[w]["run"] for w in ("4.0","3.9"))
    assert old["source_reference_sha256"]==new["source_reference_sha256"]
    assert old["trace"][0]==new["trace"][0]
    assert old["trace_sha256"]!=new["trace_sha256"]


def test_actual_plant_and_frozen_controller():
    d=json.loads(m.ARCHIVE.read_bytes())
    trace=d["cases"]["3.9"]["run"]["trace"]
    donor=m.source.radial.bc._changed_forearm_length(m.source.radial.bc.build_arm(),-.02)
    model,plant=[m.source.transfer.wall.section_arm(donor,(40,80,w)) for w in (4.,3.9)]
    j,=[i for i,k in enumerate(model.actuated_joints()) if k.name=="j2_shoulder"]
    q,v=np.array(trace[0]["q_rad"]),np.array(trace[0]["qd_rad_s"])
    tau=np.array(trace[0]["command"]["applied_nm"])
    solve=m.payload.plant(j,.0081162,.15)
    for _ in range(8):
        q,v=m.loaded.replay.SCHEDULE.servo.midpoint_step(plant,q,v,tau,1/256,plant_acceleration=solve)
    np.testing.assert_array_equal(q,trace[1]["q_rad"])
    ref,spd,acc=m.loaded.reference([trace[0]["reference_q_rad"],trace[-1]["reference_q_rad"]],[16],1)
    a=acc+36*(ref-q)+12*(spd-v)
    def demand(arm):
        return m.payload.controller.compensate(m.loaded.payload.torque(arm,q,v,a,.15),a,j,.0081162)
    np.testing.assert_allclose(demand(model),trace[1]["command"]["requested_nm"],rtol=0,atol=1e-12)
    assert np.linalg.norm(demand(model)-demand(plant))>1e-5
