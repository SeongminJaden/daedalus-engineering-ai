from pathlib import Path
import json
import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_detour_achieved as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-achieved-v1.json").read_text())


def test_reproduce_matched_refit_and_release_sources():
    j=model.study()
    assert j==archive()
    load=model.extension.hold.fb.dynamics.load
    releases=load(*model.SOURCE)
    nominal=load(*model.local.SOURCE)
    for name,c in j["cases"].items():
        release=releases["reused_2mm"] if name=="2mm" else releases["extended_3mm"]
        old=next(r for r in nominal["cases"] if r["trajectory"]==name and r["offset_deg"]==5)
        assert c["q_rad"]==[*old["q_rad"][:3],release["release_state"]["q_rad"]]
        assert c["q_rad"][3]!=old["q_rad"][3]
        assert c["nominal_margin_nm"]==old["exact"]["margin_nm"] and c["exact"]["decision"]=="separated"
        for mode,b in c["bounded"].items():
            assert b["budget_deg"]==old["bounded"][mode]["prior_radius_deg"]
            assert 0<b["sufficient_radius_deg"]<=b["budget_deg"]
            if b["status"]=="unresolved":
                assert b["certified_margin_nm"]<=0 and all(x["status"]=="unresolved" for x in b["searches"])


def test_torque_clocks_and_independent_witness_replay():
    j=archive()
    access=model.extension.hold.access
    original=access.loaded.model.source.matched.inputs()[-2]
    for c in j["cases"].values():
        assert c["sensor_readings"] is None and c["last_issue_tick"]+1==c["release_tick"]
        np.testing.assert_allclose(np.subtract(c["last_issue_applied_nm"],c["last_issue_gravity_250g_nm"]),c["last_issue_residual_nm"],atol=1e-12)
        for w in c["exact"]["witnesses"]:
            a=access.tare.beam.section_arm(original,(50,70,w["wall_mm"]))
            predicted=[]
            for q in c["q_rad"]:
                fk=forward_kinematics(a,q)
                jac=position_jacobian(a,q,point_world=fk.tool_position()+fk.tool[:3,:3]@w["center_tool_m"])
                predicted.extend((joint_torques(a,q,access.loaded.model.source.DENSITY)-jac.T@(w["mass_kg"]*gravity_vector()))[1:3])
            np.testing.assert_allclose(predicted,w["torque_nm"],rtol=0,atol=1e-12)
