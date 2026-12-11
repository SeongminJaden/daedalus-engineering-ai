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


def test_output_rating_reselects_stock_and_preserves_motor_and_output_failures():
    opts = STOCK | dict(upper_walls_m=[.003,.004], forearm_walls_m=[.003,.004],
                        selection_objective="min-worst-displacement")
    r = compare_gearboxes(CASES, **opts, **MOTOR, gearboxes=[("rated",-50,.82),("unrated",-50,.82),("weak",50,.8)],
                          gearbox_output_ratings=[("rated",34.8),("weak",34.)])
    rated, baseline, weak = r["options"]
    assert (baseline["common_count"], baseline["selected_stock"]["forearm_wall_m"]) == (4,.004)
    assert (rated["common_count"], rated["selected_stock"]["upper_wall_m"], rated["selected_stock"]["forearm_wall_m"]) == (2,.004,.003)
    assert weak["common_count"] == 0 and weak["selected_stock"] is None
    for opt in (rated,weak):
        row = opt["stocks"][-1]
        assert row["upper_wall_m"] == row["forearm_wall_m"] == .004
        output = row["gearbox_output_holding"]
        assert output["required_nm"] == pytest.approx(35.05422661371512)
        assert output["spare_nm"] == pytest.approx(output["rating_nm"] - 35.05422661371512)
        assert not output["passes"] and not row["passes"] and row["holding_passes"] == (opt is rated)
        assert output["governing_witness"]["load_case"] == "reserve"


def test_output_rating_equality_and_one_float_below():
    import math
    opts = dict(gearboxes=[("B",-50,.82)], **STOCK, **MOTOR)
    probe, = compare_gearboxes(CASES, **opts, gearbox_output_ratings=[("B",100)])["options"]
    rating = probe["stocks"][0]["gearbox_output_holding"]["required_nm"]
    for limit, passes in [(rating,True),(math.nextafter(rating,0),False)]:
        opt, = compare_gearboxes(CASES, **opts, gearbox_output_ratings=[("B",limit)])["options"]
        assert opt["stocks"][0]["gearbox_output_holding"]["passes"] == passes
        assert bool(opt["selected_stock"]) == passes


@pytest.mark.parametrize("ratings", [[("X",1)], [("B",2)]*2, [("B",0)], [("B",float("nan"))], [("B",float("inf"))]])
def test_output_rating_validation(ratings):
    with pytest.raises(ValueError,match="Output rating"):
        compare_gearboxes(CASES, **STOCK, **MOTOR, gearboxes=[("B",50,.82)], gearbox_output_ratings=ratings)


def test_wrist_directional_output_witnesses_and_independent_gates():
    configs = [("ok",-20,.75), ("pos",-20,.75), ("neg",-20,.75)]
    r = compare_gearboxes(CASES, **STOCK, **(MOTOR | dict(joint="j4_wrist_roll")),
                          gearboxes=configs, gearbox_directional_ratings=[("ok",3.3,.82),("pos",3.2,.82),("neg",3.3,.80)])
    assert r["feasible_options"] == ["ok"]
    for opt, pos_pass, neg_pass in zip(r["options"],[True,False,True],[True,True,False],strict=True):
        row, = opt["stocks"]
        pos, neg = (row["directional_output_holding"][key] for key in ("positive","negative"))
        assert pos["signed_peak_nm"] == pytest.approx(3.2*9.80665*.08)
        assert neg["signed_peak_nm"] == pytest.approx(-3.2*9.80665*.02)
        assert pos["required_nm"] == pytest.approx(pos["signed_peak_nm"]*1.3)
        assert neg["required_nm"] == pytest.approx(-neg["signed_peak_nm"]*1.3)
        assert pos["governing_witness"]["scenario"] == "side" and neg["governing_witness"]["scenario"] == "forward"
        assert pos["passes"] == pos_pass and neg["passes"] == neg_pass
        assert row["holding_passes"] and row["passes"] == (pos_pass and neg_pass)


def test_directional_output_stock_reselection_zero_direction_and_combined_rating():
    opts = STOCK | dict(upper_walls_m=[.003,.004], forearm_walls_m=[.003,.004], selection_objective="min-worst-displacement")
    r = compare_gearboxes(CASES, **opts, **MOTOR, gearboxes=[("B",-50,.82),("C",-50,.82)],
                          gearbox_directional_ratings=[("B",34.8,0.),("C",36,0.)],gearbox_output_ratings=[("C",34.)])
    b,c = r["options"]
    assert b["common_count"] == 2 and b["selected_stock"]["forearm_wall_m"] == .003
    neg = b["stocks"][-1]["directional_output_holding"]["negative"]
    assert neg["passes"] and neg["required_nm"] == 0 and neg["governing_witness"] is None
    assert c["common_count"] == 0 and c["stocks"][-1]["directional_output_holding"]["positive"]["passes"]


@pytest.mark.parametrize("ratings", [[("bad",1,1)], [("B",1,1)]*2, [("B",0,-1)], [("B",float("nan"),1)]])
def test_directional_rating_validation(ratings):
    with pytest.raises(ValueError,match="Directional"):
        compare_gearboxes(CASES, **STOCK, **MOTOR, gearboxes=[("B",50,.82)], gearbox_directional_ratings=ratings)


def test_backlash_chord_agrees_with_independent_fk_at_both_extremes():
    import math
    import numpy as np
    from core.assembly.kinematics import forward_kinematics
    from projects.manipulator.arm import build_arm
    from projects.manipulator.gearbox_catalog import _backlash_error
    arm = build_arm()
    poses = {"folded":[0,.15,2.7,0,0,0], "straight":[0]*6}
    span = .42
    response = _backlash_error("j2_shoulder", poses, span, 1.)
    errors = {}
    for name, q in poses.items():
        center = forward_kinematics(arm,q).tool[:3,3]
        for sign in (-1,1):
            delta = q.copy()
            delta[1] += sign*span/2
            actual = np.linalg.norm(forward_kinematics(arm,delta).tool[:3,3] - center)
            errors[name,sign] = actual
    assert response["governing_pose"] == "straight"
    for sign in (-1,1):
        assert response["centered_tool_error_m"] == pytest.approx(errors["straight",sign],abs=1e-12)
        assert errors["folded",sign] < errors["straight",sign]
    error = response["centered_tool_error_m"]
    assert _backlash_error("j2_shoulder",poses,span,error)["passes"]
    assert not _backlash_error("j2_shoulder",poses,span,math.nextafter(error,0))["passes"]
    assert _backlash_error("j6_tool_roll",{"turned":[.2,.5,1.1,.3,-.2,.6]},span,0.)["passes"]


def test_backlash_selects_gear_and_zero_span():
    result = compare_gearboxes(CASES, **STOCK, **MOTOR, gearboxes=[("fine",50,.82),("loose",50,.82),("zero",50,.82)],
                              gearbox_backlash_checks=[("fine",.001,.0005),("loose",.002,.0005),("zero",0.,0.)])
    assert result["feasible_options"] == ["fine","zero"]
    for opt in result["options"]:
        assert opt["backlash"]["passes"] == opt["stocks"][0]["passes"]
        assert opt["stocks"][0]["holding_passes"] and opt["speed"]["passes"]


@pytest.mark.parametrize("checks", [[("unknown",0,1)], [("B",.1,1)]*2, [("B",7,1)],
                                   [("B",-.1,1)], [("B",float("nan"),1)], [("B",0,-1)], [("B",0,float("inf"))]])
def test_invalid_backlash(checks):
    with pytest.raises(ValueError,match="Backlash"):
        compare_gearboxes(CASES, **STOCK, **MOTOR, gearboxes=[("B",50,.82)], gearbox_backlash_checks=checks)


def test_eccentric_tcp_changes_final_roll_backlash_decision_only():
    opts = STOCK | (MOTOR | dict(joint="j6_tool_roll"))
    opts.update(gearboxes=[("E",-20,.75)], gearbox_backlash_checks=[("E",.010,.00015)])
    origin, = compare_gearboxes(CASES, **opts)["options"]
    eccentric, = compare_gearboxes(CASES, **opts, backlash_tcp_m=[0,.04,0])["options"]
    assert origin["selected_stock"] and origin["backlash"]["centered_tool_error_m"] == 0
    assert eccentric["selected_stock"] is None and eccentric["backlash"]["radius_m"] == pytest.approx(.04)
    assert eccentric["backlash"]["centered_tool_error_m"] == pytest.approx(.0001999997916667318)
    assert eccentric["backlash"]["tcp_tool_local_m"] == [0,.04,0]
    assert eccentric["stocks"][0]["required_motor_nm"] == origin["stocks"][0]["required_motor_nm"]


def test_angled_tool_local_tcp_matches_direct_fk():
    import numpy as np
    from core.assembly.kinematics import forward_kinematics
    from projects.manipulator.arm import build_arm
    from projects.manipulator.gearbox_catalog import _backlash_error
    q = [.21,.27,1.12,.43,-.31,.65]
    point = [.08,-.035,.056,1]
    span = .17
    arm = build_arm()
    origin = (forward_kinematics(arm,q).tool @ point)[:3]
    for axis,joint in [(1,"j2_shoulder"),(5,"j6_tool_roll")]:
        r = _backlash_error(joint,{"angled":q},span,1.,point[:3])
        for sign in (-1,1):
            moved = q.copy()
            moved[axis] += sign*span/2
            end = (forward_kinematics(arm,moved).tool @ point)[:3]
            assert r["centered_tool_error_m"] == pytest.approx(np.linalg.norm(end-origin),abs=1e-14)


@pytest.mark.parametrize("tcp", [[], [1,0], [0,0,0,0], [float("nan"),0,0], [0,float("inf"),0], [0,"z",0]])
def test_invalid_tcp_coordinates(tcp):
    with pytest.raises(ValueError,match="TCP"):
        compare_gearboxes(CASES, **STOCK, **MOTOR, gearboxes=[("B",50,.82)], backlash_tcp_m=tcp)


def test_backlash_pointing_gate_coaxial_and_transverse():
    opts = STOCK | (MOTOR | dict(joint="j6_tool_roll"))
    r = compare_gearboxes(CASES, **opts, gearboxes=[("col",-20,.75),("across",-20,.75)],
                          gearbox_pointing_checks=[("col",.01,-2,0,0,0.),("across",.01,0,3,0,.003)],
                          gearbox_backlash_checks=[("across",.01,0.)])
    col, across = r["options"]
    assert r["feasible_options"] == ["col"]
    assert col["backlash"]["pointing"]["centered_axis_error_rad"] == 0
    assert "centered_tool_error_m" not in col["backlash"]
    assert across["backlash"]["position_passes"] and not across["backlash"]["passes"]
    p = across["backlash"]["pointing"]
    assert p["centered_axis_error_rad"] == pytest.approx(.005)
    assert p["tool_local_direction"] == [0,1,0] and p["spare_rad"] == pytest.approx(-.002)


def test_backlash_pointing_oblique_pose_witness_by_independent_fk():
    import math
    import numpy as np
    from core.assembly.kinematics import forward_kinematics
    from projects.manipulator.arm import build_arm
    from projects.manipulator.gearbox_catalog import _backlash_error
    poses = {"straight":[0]*6,"fold":[.2,.4,1.1,.3,-.6,.7]}
    direction = [1/3,2/3,2/3]
    span = .87
    arm = build_arm()
    errors = {}
    for name,q in poses.items():
        central = forward_kinematics(arm,q).tool[:3,:3] @ direction
        for sign in (-1,1):
            moved = q.copy()
            moved[1] += sign*span/2
            flank = forward_kinematics(arm,moved).tool[:3,:3] @ direction
            errors[name,sign] = math.atan2(np.linalg.norm(np.cross(central,flank)),np.dot(central,flank))
    p = _backlash_error("j2_shoulder",poses,span,None,pointing=(direction,1))["pointing"]
    assert p["governing_pose"] == max(errors,key=errors.get)[0]
    for sign in (-1,1):
        assert p["centered_axis_error_rad"] == pytest.approx(errors[p["governing_pose"],sign],abs=1e-14)


@pytest.mark.parametrize("row",[("unknown",.01,1,0,0,.1),("B",.01,0,0,0,.1),
                                ("B",.01,float("nan"),1,0,.1),("B",.01,1,0,0,-.1),("B",.02,1,0,0,.1)])
def test_backlash_pointing_validation(row):
    with pytest.raises(ValueError,match="Pointing|pointing"):
        compare_gearboxes(CASES, **STOCK, **MOTOR, gearboxes=[("B",50,.82)],
                          gearbox_backlash_checks=[("B",.01,.001)], gearbox_pointing_checks=[row])


def test_inverse_backlash_exact_caps_and_shared_endpoint():
    import math
    from projects.manipulator.gearbox_catalog import _backlash_error
    poses = {"folded":[0,.15,2.7,0,0,0],"extended":[0]*6}
    for pos_cap, axis_cap, active in [(.00015,.003,"pointing"),(.00010,.003,"position")]:
        def check(span):
            return _backlash_error("j6_tool_roll",poses,span,pos_cap,(0,.04,0),([0,1,0],axis_cap))
        b = check(.010)["allowable_backlash"]
        expected = min(4*math.asin(pos_cap/.08),2*axis_cap)
        assert b["max_full_span_rad"] == pytest.approx(expected,abs=1e-14)
        assert b["governing_checks"] == [active]
        assert check(b["max_full_span_rad"])["passes"] and not check(expected*1.000001)["passes"]
        for k in ("pointing","position"):
            assert b["checks"][k]["governing_pose"] in poses
    q = {"extended":[0]*6}
    zero = _backlash_error("j6_tool_roll",q,.01,0,(0,.04,0),([0,1,0],0))["allowable_backlash"]
    assert zero["max_full_span_rad"] == 0 and zero["governing_checks"] == ["position","pointing"]
    for offset, direction, length, angle in [((0,0,0),[1,0,0],0,0),((0,.04,0),[0,1,0],.1,math.pi)]:
        free = _backlash_error("j6_tool_roll",q,math.tau,length,offset,(direction,angle))
        assert free["passes"] and free["allowable_backlash"]["max_full_span_rad"] == math.tau
        assert free["allowable_backlash"]["governing_checks"] == []


def test_inverse_carries_distinct_witnesses_over_sampled_poses():
    from projects.manipulator.gearbox_catalog import _backlash_error
    poses = {"straight":[0]*6,"turned":[.21,.27,1.12,.43,-.31,.65]}
    tcp, axis = (.02,.01,.03), [0,0,1]
    both = _backlash_error("j2_shoulder",poses,.003,.0002,tcp,(axis,.001))["allowable_backlash"]
    for name, result in both["checks"].items():
        per_pose = {p:_backlash_error("j2_shoulder",{p:q},.003,.0002,tcp,(axis,.001))
                    ["allowable_backlash"]["checks"][name]["max_full_span_rad"] for p,q in poses.items()}
        assert result["max_full_span_rad"] == min(per_pose.values())
        assert result["governing_pose"] == min(per_pose,key=per_pose.get)
    assert both["checks"]["position"]["governing_pose"] != both["checks"]["pointing"]["governing_pose"]


def test_selected_holding_ratings_compare_motor_and_directional_output_utilization():
    opts = dict(upper_walls_m=[.0012], forearm_walls_m=[.0012],
                stress_limit_pa=1e8, tool_limit_m=.0008, limits_nm=[50,180,150,50,52,50],
                waypoints={"extended": [0]*6}, target_kg=20., required_reserve_kg=1.,
                wall_undersize_m=(.0001,.0001), joint="j2_shoulder", motor_rating_nm=4.,
                joint_speed_rad_s=1., motor_limit_rad_s=100.)
    report = compare_gearboxes([("center",[0,0,0])], **opts, gearboxes=[("A",-60,.8),("B",60,.8)],
            gearbox_output_ratings=[("A",220.),("B",180.)], gearbox_directional_ratings=[("B",170.,0.)])
    a, b = [o["selected_stock"]["holding_rating_comparison"] for o in report["options"]]
    assert a["governing_checks"] == ["motor_shaft"]
    assert b["governing_checks"] == ["gearbox_output_positive"]
    required = 163.8298334275
    assert a["peak_utilization"] == pytest.approx(required / (60*.8*4))
    assert b["peak_utilization"] == pytest.approx(required / 170.)
    assert b["checks"]["gearbox_output"]["utilization"] == pytest.approx(required / 180.)
    assert b["checks"]["gearbox_output_negative"]["utilization"] is None
    for comparison in (a, b):
        w = comparison["checks"][comparison["governing_checks"][0]]["governing_witness"]
        assert (w["load_case"], w["pose"], w["endpoint"]) == ("reserve", "extended", "nominal")


def test_ratio_tradeoff_reverses_controlling_independent_speed_and_hold_checks():
    opts = dict(upper_walls_m=[.0012], forearm_walls_m=[.0012],
                stress_limit_pa=1e8, tool_limit_m=.0008, limits_nm=[50,180,150,50,52,50],
                waypoints={"extended": [0]*6}, target_kg=20., required_reserve_kg=1.,
                wall_undersize_m=(.0001,.0001), joint="j2_shoulder", motor_rating_nm=4.,
                joint_speed_rad_s=1., motor_limit_rad_s=90., gearboxes=[("A",-60,.8),("B",80,.8)])
    a, b = compare_gearboxes([("center",[0,0,0])], **opts)["options"]
    required_nm = 163.8298334275
    for option, ratio, governing in [(a,60,"standstill_holding"), (b,80,"kinematic_speed")]:
        check = option["selected_stock"]["independent_rating_checks"]
        assert check["governing_checks"] == [governing]
        assert check["utilizations"]["kinematic_speed"] == pytest.approx(ratio / 90)
        assert check["utilizations"]["standstill_holding"] == pytest.approx(required_nm / (ratio*.8*4))
        assert check["motor_speed_spare_rad_s"] == 90 - ratio
    zero = compare_gearboxes([("center",[0,0,0])], **(opts | {"joint_speed_rad_s":0., "gearboxes":[("A",-60,.8)]}))
    check = zero["options"][0]["selected_stock"]["independent_rating_checks"]
    assert check["utilizations"]["kinematic_speed"] == 0. and check["motor_speed_spare_rad_s"] == 90.
