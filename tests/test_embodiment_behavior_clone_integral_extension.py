import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_integral_extension as m


@pytest.mark.parametrize("wall",["2mm","3mm"])
def test_continuous_integral_and_full_dwell(wall):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-integral-extension-v1.json").read_text())
    m.fb.bc.verify(d)
    parent=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    src=m.fb.dynamics.load(m.prior.SOURCE,parent["source_sha256"])
    old=parent["cases"][wall]
    r=d["cases"][wall]
    assert r["initial_state"]==old["final"] and r["original_termination"]=="budget_exhausted"
    assert r["initial_integral_accel_rad_s2"]==old["updates"][-1]["integral_accel_rad_s2"]
    err=np.subtract(src["target_q_rad"],old["final"]["q_rad"])
    assert r["updates"][0]["integral_accel_rad_s2"]==m.prior.integral_update(r["initial_integral_accel_rad_s2"],err).tolist()
    assert r["dwell"]==m.access.loaded.settle.rule.dwell(old["trace"][:-1]+r["trace"])
    assert r["trace"][0]["signed_projection_m"]==pytest.approx(old["trace"][-1]["position_norm_m"])
    assert r["peak_projected_overshoot_m"]==max(0,-min(a["signed_projection_m"] for a in r["trace"]))
    assert len(r["updates"])==r["additional_ticks"]<=72 and r["additional_time_s"]==r["additional_ticks"]/48
    assert not any(u["clipped"] for u in r["updates"]) and r["min_joint_travel_margin_rad"]>0
    assert r["clearance"]["observed_sampled_pass"]
