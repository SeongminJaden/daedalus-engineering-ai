"""Discrete gearbox options retain their measured standstill transfer factors."""
import pytest

from projects.manipulator.gearbox_catalog import compare_gearboxes
from projects.manipulator.payload_scenarios import compare_scenarios


CASES = [("forward",[.04,0,.02]), ("side",[0,0,-.08])]
STOCK = dict(upper_walls_m=[.004], forearm_walls_m=[.004], limits_nm=[10,40,30,10,15,10],
             stress_limit_pa=2e6, tool_limit_m=80e-6, target_kg=3., tool_mass_kg=.5,
             tool_com_m=(.08,.04,0), required_reserve_kg=.2)
MOTOR = dict(joint="j2_shoulder", motor_rating_nm=.87, joint_speed_rad_s=2., motor_limit_rad_s=101.)


def test_discrete_options_and_independent_confirmation():
    result = compare_gearboxes(CASES, **STOCK, **MOTOR,
                               gearboxes=[("A",50,.80),("B",-50,.82),("C",51,.82)])
    assert result["feasible_options"] == ["B"]
    for option, speed_pass, holding_pass in zip(result["options"], [True,True,False], [False,True,True], strict=True):
        stock, = option["stocks"]
        assert stock["holding_passes"] == holding_pass and option["speed"]["passes"] == speed_pass
        assert stock["passes"] == (speed_pass and holding_pass) == bool(option["selected_stock"])
        assert stock["required_motor_nm"] == pytest.approx(35.05422661371512 / abs(
            option["signed_reduction"]*option["static_torque_factor"]))
        assert stock["governing_witness"]["scenario"] == "forward"
    picked = result["options"][1]
    rerun = compare_scenarios(CASES, **STOCK, static_drives=[("j2_shoulder",-50,.82)],
                              motor_standstill_ratings=[("j2_shoulder",.87)], motor_speed_checks=[("j2_shoulder",2,101)])
    assert picked["common_count"] == rerun["common_count"] == 1
    assert picked["selected_stock"]["arm_link_mass_kg"] == rerun["selected"]["arm_link_mass_kg"]


@pytest.mark.parametrize("rows", [[], [()], [("A",1,1)]*9, [("A",2,1),("A",3,.5)], [("",2,1)]])
def test_catalog_bounds_and_names(rows):
    with pytest.raises(ValueError,match="gearbox|Gearbox"):
        compare_gearboxes(CASES, **STOCK, **MOTOR, gearboxes=rows)

def test_motor_pass_does_not_override_structural_failure():
    result = compare_gearboxes(CASES, **(STOCK | dict(stress_limit_pa=1.)), **MOTOR,
                               gearboxes=[("B",-50,.82)])
    option, = result["options"]
    row, = option["stocks"]
    assert row["holding_passes"] and option["speed"]["passes"]
    assert not row["passes"] and result["feasible_options"] == [] and option["selected_stock"] is None
    assert any(f["check"] == "stress" for f in row["failed_scenarios"]["forward"])
