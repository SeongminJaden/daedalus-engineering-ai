import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_integral_gain as m


@pytest.mark.parametrize("wall",["2mm","3mm"])
def test_one_gain_change_and_continuous_window(wall):
    a=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-integral-gain-v1.json").read_text())
    m.fb.bc.verify(a)
    base=m.fb.dynamics.load(m.extension.SOURCE,a["source_sha256"])
    mid=m.fb.dynamics.load(m.prior.SOURCE,base["source_sha256"])
    r=a["cases"][wall]
    old=base["cases"][wall]
    assert a["ki_s3"]==64 and a["original_ki_s3"]==base["ki_s3"]==48
    assert a["kp_s2"]==base["kp_s2"] and a["kd_s"]==base["kd_s"]
    assert a["cap_rad_s2"]==base["per_joint_integral_accel_cap_rad_s2"]
    assert r["arrival"]==old["arrival"] and r["controller_sha256"]==old["controller_sha256"]
    assert r["original_status"]==old["termination"] and r["original_final"]==old["final"]
    expected=np.clip(64*(np.array(mid["target_q_rad"])-r["arrival"]["q_rad"])/48,-3,3)
    assert np.array_equal(expected,r["commands"][0]["integral_accel_rad_s2"])
    assert r["first_end_ticks"]==m.gate.windows(r["poses"],r["commands"],.001)
    assert len(r["commands"])<=72 and r["clearance"]["observed_sampled_pass"]
    assert r["clipped_updates"]==0 and r["min_travel_margin_rad"]>0
