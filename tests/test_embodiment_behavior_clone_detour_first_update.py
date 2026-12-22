import json
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_first_update as model


def test_unbroken_first_interval_and_confirmed_mass_in_hold():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-first-update-v1.json"
    doc=json.loads(path.read_text())
    out=model.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    run=doc["run"]
    original=fb.dynamics.load(*model.estimator.history.SOURCE)["run"]
    estimate=doc["receipt"]["fit"]["estimate_kg"]
    assert [c["controller_payload_kg"] for c in run["commands"]]==[.25]+[estimate]*24
    geo=next(g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"] if g["section_design_sha256"]==original["section_sha256"])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    props=geo["cases"]["nominal"]
    q,v=(np.array(original["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    tau=np.array(original["commands"][0]["applied_nm"])
    def solve(arm,q,v,tau,density):
        m,g,c=out.plant.plant_terms(arm,q,v,props,.275,density=density)
        return np.linalg.solve(m,tau-g-c)
    for _ in range(4):
        q,v=fb.midpoint_step(arm,q,v,tau,1/192,plant_acceleration=solve)
    assert run["commands"][1]["update_state"]==dict(q_rad=q.tolist(),v_rad_s=v.tolist())
    second=run["commands"][1]
    m,g,c=out.plant.plant_terms(arm,q,v,props,estimate)
    np.testing.assert_allclose(m@second["demanded_acceleration_rad_s2"]+g+c,second["requested_nm"],atol=1e-12)
    h=run["hold"]
    q,v=(np.array(h["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    _,target,_=out.leg.protocol()
    first=h["commands"][0]
    m,g,c=out.plant.plant_terms(arm,q,v,props,estimate)
    np.testing.assert_allclose(m@(fb.KP*(target-q)-13.2*v+first["integral_rad_s2"])+g+c,first["requested_nm"],atol=1e-12)
    assert doc["hold_controller_payload_kg"]==estimate
    assert h["carried_integral_rad_s2"]==[0.]*6
    assert h["poses"][0]==dict(tick=0,**run["arrival"])
