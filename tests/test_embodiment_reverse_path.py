import json
import numpy as np
import pytest

from projects.manipulator import embodiment_reverse_path as pilot
from projects.manipulator.embodiment_path_replay import ROOT


def test_reverse_positions_velocities_accelerations_and_reference():
    points = list(pilot.qualified_designs())[0][3]
    q = np.array([p["q_rad"] for p in points["waypoints"]])
    times = np.linspace(0.,2.,len(q))
    before = list(pilot.segment_samples(q,times,8))
    after = list(pilot.segment_samples(q[::-1],times,8))
    for x,y in zip(before,reversed(after)):
        for i,sign in ((2,1),(3,-1),(4,1)):
            np.testing.assert_allclose(x[i],sign*y[i],atol=1e-11)
    original = pilot.waypoints(pilot.TARGETS[0],pilot.TARGETS[1],96)
    for x,y in zip(original,reversed(pilot.cartesian_reference(96))):
        for field in ("position_base_m","rotation_base"):
            np.testing.assert_allclose(x[field],y[field],atol=1e-13)


def test_nominal_torque_time_reversal_and_loaded_limits():
    before = json.loads((ROOT/"embodiment-path-load-v1.json").read_bytes())
    after = pilot.study()
    for a,b in zip(before["cases"],after["cases"]):
        assert a["design_sha256"]==b["design_sha256"]
        assert b["qualified"] and b["torque_evaluations"]==108
        assert min(m["margin_rad"] for m in b["travel_margins"])>0
        np.testing.assert_allclose(b["endpoint_qd_rad_s"],0.,atol=1e-12)
        nominal,loaded = b["torque_screens"]
        np.testing.assert_allclose(a["peak_abs_output_nm"],nominal["peak_abs_output_nm"],atol=1e-9)
        assert 0 < min(loaded["margins_nm"]) < min(nominal["margins_nm"])


def test_missing_ik_failure_remains_unqualified():
    role,choice,arm,design = next(pilot.qualified_designs())
    rows = [dict(r,solved=(r["index"]!=0)) for r in design["waypoints"]]
    result = pilot.analyze(role,choice,arm,dict(design,waypoints=rows))
    assert not result["qualified"]
    assert result["kinematic_screen"]["failed_waypoints"]==[12]
    assert result["torque_screens"]==[]
