import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_midwall_integral as m


def test_bounded_integrator_unwinds():
    bounded=m.integral_update(np.array([2.9,-2.9]),np.array([10.,-10.]))
    assert bounded.tolist()==[m.CAP,-m.CAP]
    assert np.all(abs(m.integral_update(bounded,np.array([-1.,1.])))<m.CAP)


@pytest.mark.parametrize("wall",["2mm","3mm"])
def test_common_controller_archive_and_dwell(wall):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-midwall-integral-v1.json").read_text())
    m.fb.bc.verify(d)
    parent=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    row=d["cases"][wall]
    assert row["controller_sha256"]==d["cases"]["2mm"]["controller_sha256"]
    assert row["arrival"]==parent["cases"][wall]["arrival"]
    assert row["trace"][0]["speed_m_s"]==row["arrival"]["tcp_speed_m_s"]
    assert row["control_verification"]==parent["cases"][wall]["verification"]
    assert row["dwell"]==m.access.loaded.settle.rule.dwell(row["trace"])
    assert row["clipped_updates"]==0 and row["min_joint_travel_margin_rad"]>0
    assert row["clearance"]["observed_sampled_pass"]
    error=np.array(parent["target_q_rad"])-row["arrival"]["q_rad"]
    assert row["updates"][0]["integral_accel_rad_s2"]==m.integral_update(np.zeros(6),error).tolist()
