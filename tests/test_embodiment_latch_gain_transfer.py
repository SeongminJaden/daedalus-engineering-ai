import json
import numpy as np
from projects.manipulator import embodiment_latch_gain_transfer as study


def test_byte_regeneration_without_training(monkeypatch):
    def forbidden(*args):
        raise AssertionError("No fitting on evaluation")
    monkeypatch.setattr(study.ancestor,"fit",forbidden)
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_shared_handoff_reference_and_independent_torque_witness():
    d=json.loads(study.ARCHIVE.read_text())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for wall,c in d["cases"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        start=c["second_start"]
        assert start=={k:c["first"]["run"]["trace"][-1][k] for k in study.rail.STATE}
        knots=[start["reference_q_rad"],c["second_ik"]["retarget_q_rad"]]
        for name,result in c["second"].items():
            kp,kd=d["kp_kd"][name]
            run=result["run"]
            trace=run["trace"]
            assert all(start[k]==trace[0][k] for k in study.rail.STATE)
            assert trace[-1]["reference_q_rad"]==knots[-1]
            idx=5
            row=trace[idx]
            q,v=map(np.array,(row["q_rad"],row["qd_rad_s"]))
            target,speed,acc=study.loaded.reference(knots,[16],idx)
            demand=acc+kp*(target-q)+kd*(speed-v)
            expected=study.loaded.payload.torque(arm,q,v,demand,study.loaded.MASS)
            expected[1]+=run["controller_inertia_kg_m2"]*demand[1]
            np.testing.assert_allclose(row["command"]["requested_nm"],expected,rtol=0,atol=1e-12)


def test_stated_limits_and_pole_placement():
    d=json.loads(study.ARCHIVE.read_text())
    assert d["goals"]==[[.4403,.1901,.0258],[.4598,.1709,.027]]
    omega=4/(d["deadlines_s"][1]-d["deadlines_s"][0])
    assert d["kp_kd"]["fixed_gain"]==[omega**2,2*omega]
    prior=json.loads(study.ancestor.ARCHIVE.read_text())
    assert d["limits"]==prior["limits"] and prior["model_sha256"]==d["policy_sha256"]
