import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_table_wall_replay as model


def test_actual_gravity_hold_inertia_and_nominal_controller_torque():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-table-wall-replay-v1.json"
    data=json.loads(p.read_text())
    out=model.wall.adoption.lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    geo=next(g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    thin,nominal=geo["cases"]["thin"],geo["cases"]["nominal"]
    assert fb.bc._digest(thin)==data["physical_rigid_properties_sha256"]!=data["controller_rigid_properties_sha256"]
    run=data["run"]
    h=run["hold"]
    assert h["initial_state"]=={k:run["arrival"][k] for k in ("q_rad","v_rad_s")}
    registered=fb.dynamics.load(*model.SOURCE)["cases"]["thin"]
    estimate=registered["lookup"]["estimate_kg"]
    assert run["motion"]["control_tick_q_rad"][1]==registered["q1_rad"]
    assert [r["controller_payload_kg"] for r in run["commands"]]==[.25,.25]+[estimate]*23
    q,v=(np.array(h["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    first=h["commands"][0]
    _,target,_=out.leg.protocol()
    m,g,c=out.plant.plant_terms(arm,q,v,nominal,estimate)
    np.testing.assert_allclose(first["requested_nm"],m@(fb.KP*(target-q)-13.2*v+first["integral_rad_s2"])+g+c)
    _,gravity,_=out.plant.plant_terms(arm,q,np.zeros_like(v),thin,.275)
    np.testing.assert_allclose(first["channel_residual_nm"],(first["applied_nm"]-gravity)[1:3])
    def solve(arm,q,v,tau,density):
        m,g,c=out.plant.plant_terms(arm,q,v,thin,.275,density=density)
        return np.linalg.solve(m,tau-g-c)
    for _ in range(4):
        q,v=fb.midpoint_step(arm,q,v,np.array(first["applied_nm"]),1/192,plant_acceleration=solve)
    np.testing.assert_array_equal(h["poses"][1]["q_rad"],q)
    np.testing.assert_array_equal(h["poses"][1]["v_rad_s"],v)
    with pytest.raises(ValueError):
        model.run_case("unregistered")
