import json
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_reset_recovery as model


def test_same_achieved_arrival_first_oracle_torque_and_release_gate():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-reset-recovery-v1.json"
    doc=json.loads(path.read_text())
    out=model.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    ref=fb.dynamics.load(*model.SOURCE)["run"]
    h=doc["hold"]
    assert fb.bc._digest({k:ref[k] for k in ("motion","commands","arrival","frozen_integral_rad_s2","command_reference_sha256")})==doc["outbound_sha256"]
    assert h["initial_state"]==ref["hold"]["initial_state"] and h["carried_integral_rad_s2"]==ref["frozen_integral_rad_s2"]
    q,v=(np.asarray(h["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    assert np.any(v)
    geo=next(g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"] if g["section_design_sha256"]==doc["section_sha256"])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    _,target,_=out.leg.protocol()
    cmd=h["commands"][0]
    m,g,c=out.plant.plant_terms(arm,q,v,geo["cases"]["nominal"],.275)
    np.testing.assert_allclose(cmd["requested_nm"],m@(fb.KP*(target-q)-13.2*v+cmd["integral_rad_s2"])+g+c,atol=1e-12)
    assert cmd["requested_nm"]!=ref["hold"]["commands"][0]["requested_nm"]
    limit=fb.dynamics.load(*out.leg.extension.SOURCE)["command_residual_limit_nm"]
    assert h["first_end_ticks"]==out.leg.hold.combined.windows(h["poses"],h["commands"],limit)
    assert doc["comparison"]["hold_entry_oracle"]==model.prior.matrix.metrics(ref["motion"],h)
