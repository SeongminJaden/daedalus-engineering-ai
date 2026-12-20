import json

import numpy as np
import pytest
from scipy.interpolate import CubicHermiteSpline

from projects.manipulator import embodiment_riser_time_scale as study


def test_time_stretch_preserves_joint_path_and_scales_derivatives():
    command=dict(command_ik=[{"q_rad":[v]} for v in (0.,1.,.3)],times_s=[0.,1.,2.],rates_rad_s=[[0.],[.25],[0.]],status="pass")
    result=study.retime(command,1.5)
    q=np.array([r["q_rad"] for r in command["command_ik"]])
    reference=CubicHermiteSpline(command["times_s"],q,command["rates_rad_s"])
    slower=CubicHermiteSpline(result["times_s"],q,result["rates_rad_s"])
    t=np.linspace(0.,2.,31)
    for order in (0,1,2):
        np.testing.assert_allclose(slower(t*1.5,order),reference(t,order)/1.5**order,atol=1e-14)
    with pytest.raises(ValueError):
        study.retime(command,.9)


def test_archive_compares_identical_physical_case_and_actual_times():
    base=study.redesign.evidence.ref
    old=base.frozen(study.redesign.RISER,study.redesign.RISER_SHA)
    result=json.loads((base.ROOT/"embodiment-riser-time-scale-v1.json").read_bytes())
    original=max(old["cases"],key=lambda c:c["trial"]["support"]["lower_nm_rad"])
    assert result["original_trial"]==original["trial"]
    assert result["condition"]==original["condition"]
    run=result["run"]
    assert result["sample_count"]==960 and run["updates"]==480
    assert run["transfer_end"]["tick"]==144 and run["transfer_end"]["time_s"]==3
    assert run["hold_end"]["tick"]==240 and run["hold_end"]["time_s"]==5
    assert result["checks"]["sampled_displacement"]==(result["peak"]["displacement_m"]<=result["limits"]["displacement_limit_m"])
    assert result["checks"]["tracking"]==(run["transfer_position_rms_m"]<=result["limits"]["tracking_cap_m"])
    assert result["checks"]["actuator"]==(max(run["peak_requested_nm"])<=10 and not any(run["clip_counts"]))
