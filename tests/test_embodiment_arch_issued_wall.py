import json
import math
import numpy as np
import pytest
from projects.manipulator import embodiment_arch_issued_wall as m

PATH=m.grid.fixed.bc.ROOT/"embodiment-arch-issued-wall-v1.json"


def test_exact_regeneration():
    assert PATH.read_bytes()==(json.dumps(m.study(),indent=2,allow_nan=False)+"\n").encode()


def test_roster_and_byte_identical_parent_controls():
    doc=json.loads(PATH.read_bytes())
    old=m.fixed.load(*m.PARENT)
    assert doc["task"]==old["task"] and doc["protocol"]==old["protocol"]
    counts={"abstained":0,"evaluated":0}
    for pair,control in zip(doc["pairs"],old["pairs"],strict=True):
        for row,src in zip(pair["rows"],control["rows"],strict=True):
            counts[row["gate"]]+=1
            for key,value in src.items():
                if key!="scenarios":
                    assert row[key]==value
            if row["gate"]=="abstained":
                assert row["walls"] is None
                continue
            assert json.dumps(row["walls"]["4"]["scenarios"],indent=2)==json.dumps(src["scenarios"],indent=2)
            assert len({w["design_sha256"] for w in row["walls"].values()})==3
            for wall in row["walls"].values():
                assert [r["payload_kg"] for r in wall["scenarios"]]==[0.,.125,.25]
                for result in wall["scenarios"]:
                    run=result["execution"]
                    assert run["sites"][-1]["time_s"]==row["duration_s"] and run["max_elbow_residual_nm"]<1e-8
                    for cmd in run["commands"]:
                        np.testing.assert_array_equal(np.clip(cmd["requested_nm"],-10.,10.),cmd["applied_nm"])
    assert counts=={"abstained":16,"evaluated":4}


def test_loaded_stress_witness_from_applied_command_history():
    d=json.loads(PATH.read_bytes());pair=d["pairs"][0]
    row=next(r for r in pair["rows"] if r["walls"])
    original=m.fixed.load(*m.prior.SOURCE)
    source=next(r for r in original["pairs"][0]["rows"] if r["target_sha256"]==row["target_sha256"])
    route=m.fixed.load(*m.grid.base.stock.SOURCE)
    arm=m.model(pair["forearm_change_m"],route["extension_local_x_m"],3)
    run=row["walls"]["3"]["scenarios"][-1]["execution"]
    w=run["peaks"]["peak_stress_pa"]
    q=np.array(source["trial"]["rows"][0]["retained_q_rad"]);v=np.zeros(6)
    dt=row["duration_s"];torques={c["time_s"]:np.array(c["applied_nm"]) for c in run["commands"]}
    clock=sorted(set(torques)|{dt}|{i/800 for i in range(math.ceil(dt*800))})
    point=m.prior.dyn.point
    def accel(arm,q,v,tau,density):
        return point.acceleration(arm,q,v,tau,density,delta=0.,payload_kg=.25)
    for i,t in enumerate(clock):
        if t in torques and not (t==w["time_s"] and w["side"]=="left"):
            tau=torques[t]
        if t==w["time_s"]:
            break
        q,v=point.fb.midpoint_step(arm,q,v,tau,clock[i+1]-t,plant_acceleration=accel)
    assert t==w["time_s"]
    a=accel(arm,q,v,tau,2700.)
    obj=m.prior.dyn.structure.structure
    load=obj.wrench(arm,q,v,a,.25,(0.,0.,0.))
    assert load["projected_elbow_output_nm"]==pytest.approx(tau[2],abs=1e-8)
    corners=obj.beam.corners(arm.link("forearm"),load["effective_force_n"],load["effective_moment_nm"])
    assert max(abs(x) for x in corners.values())==pytest.approx(w["peak_stress_pa"],rel=1e-10)
