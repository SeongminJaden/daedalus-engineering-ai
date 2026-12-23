import json
import pytest
from drivetrain.selection.select import Requirement, evaluate_candidate
from projects.manipulator import embodiment_arch_base_effort_margin as study


def test_exact_archive_matches_catalog_torque_checks():
    result = study.study()
    path = study.replay.wall.family.bc.ROOT / "embodiment-arch-base-effort-margin-v1.json"
    assert (json.dumps(result,indent=2,allow_nan=False)+"\n").encode() == path.read_bytes()
    assert result["speed_check"] is None and result["overall_drive_feasibility"] is None
    for run in result["runs"]:
        assert run["waypoint_passes"] == [True,False,True,True]
        for joint in run["joints"]:
            for motor in study.motors():
                for gear in study.gearboxes():
                    # The dummy speed only satisfies the catalog API; compare its four torque checks.
                    req = Requirement(joint["joint"],joint["rms_nm"],joint["peak_abs_nm"],0.)
                    checks = [c for c in evaluate_candidate(motor,gear,req).checks if c.unit=="N m"]
                    assert len(checks) == 4
                    cap = joint["pairs"][motor.id+"/"+gear.id]
                    assert cap["within_both_torque_bounds"] == all(c.passes for c in checks)


def test_equality_over_bound_and_invalid_demand():
    caps = dict(peak_nm=4.,rms_proxy_nm=2.)
    assert study.margins(caps,4.,2.)["within_both_torque_bounds"]
    assert not study.margins(caps,4.01,2.)["within_both_torque_bounds"]
    assert not study.margins(caps,4.,2.01)["within_both_torque_bounds"]
    with pytest.raises(ValueError):
        study.margins(caps,float("nan"),1.)
