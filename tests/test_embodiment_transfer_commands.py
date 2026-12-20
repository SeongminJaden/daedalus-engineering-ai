import json

import numpy as np
import pytest
from scipy.interpolate import CubicHermiteSpline

from projects.manipulator import embodiment_transfer_commands as study
from projects.manipulator.embodiment_fixture_slope_load import DENSITY, inverse_dynamics, point_terms


def archive():
    return json.loads((study.fixture.ROOT / "embodiment-transfer-commands-v1.json").read_bytes())


def test_locked_commands_and_load_inventory():
    result = archive()
    assert len(result["development_control"]) == 2
    assert all(c["max_command_joint_difference_rad"] <= 1e-10 for c in result["development_control"])
    m,p = study.qualification.assets()
    qualification = study.fixture.load(study.QUAL, study.QUAL_SHA)
    _,_,arm = next(t for t in study.qualification.frozen_arms() if t[0] == "candidate")
    for path,s in zip(qualification["tasks"],result["stations"],strict=True):
        cmd = study.command(arm,path,p,m["reference"])
        assert cmd["status"] == s["command"]["status"] == "pass"
        np.testing.assert_allclose(cmd["rates_rad_s"],s["command"]["rates_rad_s"],atol=1e-10,rtol=0)
        np.testing.assert_allclose([k["q_rad"] for k in cmd["command_ik"]],
                                   [k["q_rad"] for k in s["command"]["command_ik"]],atol=1e-10,rtol=0)
        assert len(s["conditions"]) == len({(c["physical_wall_mm"],c["assignment"],c["velocity_phase"])
                                          for c in s["conditions"]}) == 12
        for wall in s["physical_load_screens"]:
            assert [r["payload_kg"] for r in wall["loads"]] == [.50,.55]
            assert all(r["sites"] == 108 and r["internal_knot_jumps_checked"] == 11 for r in wall["loads"])
            assert all(r["passes"] == all(j["margin_nm"]>=0 for j in r["joint_peaks"]) for r in wall["loads"])
            assert all(c["status"]==("eligible" if wall["status"]=="pass" else "excluded")
                       for c in s["conditions"] if c["physical_wall_mm"]==wall["physical_wall_mm"])
    assert result["assigned_cases"] == result["eligible_cases"] + result["excluded_cases"] == 24
    assert result["controller_cases_executed"] == 0


def test_governing_loaded_torque_direct_replay():
    data = archive()
    records = [(j["margin_nm"],j,s,w,load) for s in data["stations"] for w in s["physical_load_screens"]
               for load in w["loads"] for j in load["joint_peaks"]]
    _, j,s,wall,load = min(records,key=lambda v:v[0])
    _,p = study.qualification.assets()
    _,_,base = next(t for t in study.qualification.frozen_arms() if t[0]=="candidate")
    plant = study.section_arm(base,(80,100,wall["physical_wall_mm"]))
    cmd = s["command"]
    spline = CubicHermiteSpline(cmd["times_s"],[k["q_rad"] for k in cmd["command_ik"]],cmd["rates_rad_s"])
    i = j["segment"]
    t = np.diff(cmd["times_s"])[i]*j["subdivision"]/8
    def sample(order):
        return np.array([np.polyval(np.polyder(c,order),t) for c in spline.c[:,i,:].T])
    q,v,a = map(sample, (0,1,2))
    inertia,gravity,bias = point_terms(plant,q,v,load["payload_kg"],p["controller"]["known_payload_center_tool_m"])
    torque = inverse_dynamics(plant,q,v,a,DENSITY)+inertia@a+gravity+bias
    index = [x.name for x in plant.actuated_joints()].index(j["joint"])
    assert torque[index] == pytest.approx(j["signed_peak_nm"],abs=1e-10)
    assert 10.-abs(torque[index]) == pytest.approx(j["margin_nm"],abs=1e-10)


def test_prior_exclusion_does_not_generate_commands():
    assert study.command(None,dict(kinematic_pass=False),None,None)["status"]=="excluded_by_qualification"
