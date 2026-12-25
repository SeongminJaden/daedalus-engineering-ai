import json
import numpy as np
import pytest
from core.assembly.kinematics import position_jacobian
from projects.manipulator import embodiment_lateral_rotor_replay as rotor
from projects.manipulator import embodiment_bayonet_wall_demand as study


def test_archive_regeneration_without_integration(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Matched-motion comparison attempted a rollout")
    monkeypatch.setattr(rotor.loaded.replay.SCHEDULE.servo,"midpoint_step",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_matching_rows_and_all_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    thin,thick=[d["cases"][k] for k in ("3.5","4.0")]
    assert len(thick["rows"])==len(thin["rows"])==600
    assert [(r["tick"],r["side"]) for r in thick["rows"]]==[(r["tick"],r["side"]) for r in thin["rows"]]
    assert thick["design_sha256"]!=thin["design_sha256"]
    assert thick["forearm_mass_kg"]>thin["forearm_mass_kg"]
    assert d["changed_plant_task_outcome"] is None
    assert d["eligible_wall_mm"]==[float(k) for k,v in d["cases"].items() if all(v["checks"].values())]
    for v in d["cases"].values():
        assert v["checks"]["torque"]==(max(max(map(abs,r["torque_nm"])) for r in v["rows"])<=3.5)
        assert v["checks"]["stress"]==(max(r["stress_pa"] for r in v["rows"])<=100000.)
        assert len(v["cad"])==5 and all(len(s["pairs"])==10 for s in v["cad"])


def test_forward_dynamics_at_new_torque_peak():
    d=json.loads(study.ARCHIVE.read_bytes())
    case=d["cases"]["4.0"]
    i=max(range(len(case["rows"])),key=lambda i:max(map(abs,case["rows"][i]["torque_nm"])))
    row=case["rows"][i]
    pin=study.source.radial.previous.pinned
    structure=pin(study.parent.ARCHIVE,study.SHA)
    trace=pin(study.parent.timestep.ARCHIVE,study.parent.SHA)["refined"]["trace"]
    s=trace[row["tick"]]
    q,v=map(np.asarray,(s["q_rad"],s["qd_rad_s"]))
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    tau=np.asarray(row["torque_nm"])+position_jacobian(arm,q).T@np.asarray([0.,-s["force_n"],0.])
    accel=rotor.plant(1,d["baseline_identity"]["inertia_kg_m2"])(arm,q,v,tau,2700.)
    np.testing.assert_allclose(accel,structure["rows"][i]["qdd_rad_s2"],rtol=0,atol=1e-8)
