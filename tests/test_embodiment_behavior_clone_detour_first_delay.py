import json
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_first_delay as model


def test_delayed_adoption_preserves_two_commands_and_state():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-first-delay-v1.json"
    doc=json.loads(path.read_text())
    out=model.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    instant=fb.dynamics.load(*model.SOURCE)
    fixed=fb.dynamics.load(*model.immediate.estimator.history.SOURCE)["run"]
    assert doc["receipt"]==instant["receipt"]
    run=doc["run"]
    geo=next(g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"] if g["section_design_sha256"]==run["section_sha256"])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    props=geo["cases"]["nominal"]
    q,v=(np.array(fixed["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    def solve(arm,q,v,tau,density):
        m,g,c=out.plant.plant_terms(arm,q,v,props,.275,density=density)
        return np.linalg.solve(m,tau-g-c)
    for cmd,base in zip(run["commands"][:2],fixed["commands"][:2],strict=True):
        assert cmd["applied_nm"]==base["applied_nm"] and cmd["requested_nm"]==base["requested_nm"]
        for _ in range(4):
            q,v=fb.midpoint_step(arm,q,v,np.array(cmd["applied_nm"]),1/192,plant_acceleration=solve)
    assert run["commands"][2]["update_state"]==dict(q_rad=q.tolist(),v_rad_s=v.tolist())
    estimate=doc["receipt"]["fit"]["estimate_kg"]
    assert [c["controller_payload_kg"] for c in run["commands"]]==[.25]*2+[estimate]*23
    h=run["hold"]
    q,v=(np.array(h["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    _,target,_=out.leg.protocol()
    m,g,c=out.plant.plant_terms(arm,q,v,props,estimate)
    first=h["commands"][0]
    np.testing.assert_allclose(first["requested_nm"],m@(fb.KP*(target-q)-13.2*v+first["integral_rad_s2"])+g+c)
    assert h["initial_state"]=={k:run["arrival"][k] for k in ("q_rad","v_rad_s")}
