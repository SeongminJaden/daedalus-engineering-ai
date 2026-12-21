import json
import numpy as np
from projects.manipulator import embodiment_behavior_clone_wall_transfer as m


def test_controller_and_plant_dispatched_separately(monkeypatch):
    f=m.matched.fb
    _,_,pair,goal,controller,plant,_=m.matched.inputs()
    seen=[]
    def request(model,*args):
        assert model is controller
        seen.append("controller")
        return np.zeros(6)
    def step(model,q,v,applied,dt):
        assert model is plant
        seen.append("plant")
        return q+100,v
    monkeypatch.setattr(f.dynamics,"inverse_dynamics",request)
    monkeypatch.setattr(f,"midpoint_step",step)
    knots=np.array([k["q_rad"] for k in pair["policies"]["teacher"]["knots"]])
    run=f.simulate(plant,knots,goal,4,integrator="explicit_midpoint",controller_arm=controller)
    assert seen==["controller","plant"] and run["termination"]=="joint_travel"
    assert run["endpoint_goal_error_m"] is None


def test_frozen_matched_comparison():
    f=m.matched.fb
    doc=json.loads((f.bc.ROOT/"embodiment-behavior-clone-wall-transfer-v1.json").read_text())
    f.bc.verify(doc)
    old=f.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    assert doc["plant_design_sha256"]==old["variant_sha256"]!=doc["controller_design_sha256"]
    for i,row in enumerate(doc["comparisons"]):
        for n in ("teacher","learned"):
            a=old["cases"][n]["runs"][i]
            b=doc["cases"][n]["runs"][i]
            assert a["plant_dt_s"]==b["plant_dt_s"]==1/row["plant_hz"]
            for k,delta in row["transfer_minus_matched"][n].items():
                assert delta==b[k]-a[k]
    assert doc["endpoint_refinement"]==m.matched.short.ref.compare([(r["plant_hz"],r["transfer_endpoints_um"]) for r in doc["comparisons"]])[0]
