import hashlib
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_detour_nominal_thick_wall as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-detour-nominal-thick-wall-v1.json")


def test_only_wall_and_consistent_mass_inertia():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="863ef8024c7c2456568a6e7f5d3376ce95e843711269e3bb8de4ae2a1d39ba1f"
    r=json.loads(raw)
    arm=study.earlier.parent.replay.ticks.parent.stock.build_arm()
    arm.link("base_column").genome.section.outer_height_m=.15
    link=arm.link("forearm")
    for key,t in (("original",.004),("variant",.0045)):
        s=r[key]
        link.genome.section.wall_thickness_m=t
        assert study.earlier.parent.replay.ticks.parent.digest(arm.model_dump(mode="json"))==s["design_sha256"]
        assert s["mass_kg"]==pytest.approx(2700*link.length_m*(.05*.07-(.05-2*t)*(.07-2*t)))
    assert (np.linalg.eigvalsh(np.array(r["variant"]["com_inertia_kg_m2"])-r["original"]["com_inertia_kg_m2"])>0).all()


def test_clock_command_identity_and_structural_witness():
    r=json.loads(ARCHIVE.read_bytes())
    old=json.loads(study.SOURCE_PATH.read_bytes())
    arm=study.earlier.parent.replay.ticks.parent.stock.build_arm()
    arm.link("base_column").genome.section.outer_height_m=.15
    arm.link("forearm").genome.section.wall_thickness_m=.0045
    replay=study.earlier.parent.replay
    for s in r["stages"]:
        control=next(w for w in old["stages"] if w["stage"]==s["stage"])
        for x,y in zip(s["run"]["trace"],control["run"]["trace"],strict=True):
            assert x["reference_q_rad"]==y["reference_q_rad"] and x["time_s"]==y["time_s"]
    s=r["stages"][0]
    b=replay.SCHEDULE.parent.beam
    peak=s["metrics"]["peaks"]["stress_pa"]
    t=peak["tick"]
    q,v=map(np.array,(s["run"]["trace"][t]["q_rad"],s["run"]["trace"][t]["qd_rad_s"]))
    torque=np.array(s["run"]["trace"][peak["torque_tick"]]["command"]["applied_nm"])
    accel=b.forward_dynamics(arm,q,v,torque,2700.)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    stress=b.beam.response(arm,b.beam.section(arm),(q,v,accel),0.,torque,elbow)["peak_stress_pa"]
    assert stress==pytest.approx(peak["stress_pa"],abs=1e-8)
