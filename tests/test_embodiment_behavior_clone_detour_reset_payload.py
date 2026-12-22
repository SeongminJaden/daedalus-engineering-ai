import json
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_reset_payload as model


def test_physical_and_controller_masses_and_first_requests_on_both_stages():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-reset-payload-v1.json"
    doc=json.loads(path.read_text())
    out=model.matrix.reset.matched.timing.timing.prior.outbound
    leg=out.leg
    fb,access=leg.hold.fb,leg.hold.access
    geometry=next(r for r in fb.dynamics.load(*out.plant.SOURCE)["candidates"] if r["dimensions_mm"]==[70,100,1.4])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geometry["dimensions_mm"])
    run=doc["run"]
    control=fb.dynamics.load(*model.matrix.SOURCE)["run"]
    assert run["initial_state"]==control["initial_state"] and run["payload_kg"]==doc["physical_payload_kg"]==.275
    h=run["hold"]
    assert h["carried_integral_rad_s2"]==[0.]*6
    assert h["initial_state"]=={k:run["arrival"][k] for k in ("q_rad","v_rad_s")}
    _,target,_=leg.protocol()
    for state,command,demand in ((run["initial_state"],run["commands"][0],run["commands"][0]["demanded_acceleration_rad_s2"]),
                                (h["initial_state"],h["commands"][0],fb.KP*(target-h["initial_state"]["q_rad"])
                                 -13.2*np.asarray(h["initial_state"]["v_rad_s"])+h["commands"][0]["integral_rad_s2"])):
        q,v=(np.asarray(state[k]) for k in ("q_rad","v_rad_s"))
        m,g,c=out.plant.plant_terms(arm,q,v,geometry["cases"]["nominal"],.25)
        np.testing.assert_allclose(command["requested_nm"],m@demand+g+c,atol=1e-12)
    q=np.asarray(h["initial_state"]["q_rad"])
    _,g,_=out.plant.plant_terms(arm,q,np.zeros_like(q),geometry["cases"]["nominal"],.275)
    np.testing.assert_allclose(h["commands"][0]["channel_residual_nm"],(h["commands"][0]["applied_nm"]-g)[1:3])
    assert model.matrix.metrics(run["motion"],h)==doc["comparison"]["underestimate"]
