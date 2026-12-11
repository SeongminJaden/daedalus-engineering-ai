"""Elastic axial strains of the gravity-loaded upper-arm and forearm tubes."""
import math

import pytest

from core.materials import get_material
from projects.manipulator.arm import Section, build_arm, starting_sections
from projects.manipulator.payload import screen
from projects.manipulator.payload_bending import beam_response


def test_vertical_series_springs_independent_solution_and_reversal():
    arm = build_arm()
    material = get_material(arm.material_id)
    poses = {"up":[0,math.pi/2,0,0,0,0],"down":[0,-math.pi/2,0,0,0,0]}
    data = beam_response(arm,poses,material,2.5,.5,(0,0,0),include_link_weight=False,
                         beam_axial_limit_m=1.)["tool_with_beam_axial_strain"]
    expected = 0.
    for link_name in ("upper_arm","forearm"):
        link = arm.link(link_name)
        section = link.genome.section
        h,w,t = section.outer_height_m,section.outer_width_m,section.wall_thickness_m
        area = h*w-(h-2*t)*(w-2*t)
        delta = 3*9.80665*link.length_m/(material.axial_modulus_pa()*area)
        expected += delta
        for pose,sign in [("up",-1),("down",1)]:
            tube = data["poses"][pose]["tubes"][link_name]
            assert tube["elongation_m"] == pytest.approx(sign*delta,rel=1e-12,abs=1e-18)
            assert tube["root_force_n"] == pytest.approx(sign*3*9.80665)
    for pose in poses:
        assert data["poses"][pose]["total_world_m"] == pytest.approx([0,-expected,0],abs=1e-17)


def test_distributed_weight_and_horizontal_control():
    arm = build_arm()
    material = get_material(arm.material_id)
    poses = {"vertical":[0,math.pi/2,0,0,0,0],"horizontal":[0]*6}
    data = beam_response(arm,poses,material,0,0,(0,0,0),beam_axial_limit_m=1.)
    rows = data["tool_with_beam_axial_strain"]["poses"]
    tube = rows["vertical"]["tubes"]["forearm"]
    link = arm.link("forearm")
    distal = sum(arm.link(n).mass_kg(material.density_kg_m3) for n in ("wrist_roll_body","wrist_pitch_body","tool_flange"))
    expected = -(distal+.5*link.mass_kg(material.density_kg_m3))*9.80665*link.length_m
    expected /= material.axial_modulus_pa()*link.genome.section_properties().area_m2
    assert tube["elongation_m"] == pytest.approx(expected,rel=1e-12)
    assert rows["horizontal"]["axial_world_m"] == [0,0,0]
    assert rows["horizontal"]["total_world_m"] == data["tool_bending"]["poses"]["horizontal"]["total_world_m"]


def test_wall_reduction_crosses_axial_displacement_allowance():
    q = {"upright":[0,math.pi/2,0,0,0,0]}
    r = screen([100]*6,3.,waypoints=q,section_overrides={"upper_arm":Section(.08,.06,.002),
               "forearm":Section(.07,.05,.002)},beam_axial_limit_m=3e-7)
    for key, expected, passed in [("baseline",.198444217646,True),("candidate",.363450928437,False)]:
        design = r[key]["tool_with_beam_axial_strain"]
        assert design["passes"] == passed and design["peak_pose"] == "upright"
        assert design["peak_m"]*1e6 == pytest.approx(expected)
    assert "tool_with_beam_axial_strain" not in screen([100]*6,3.,waypoints=q)


@pytest.mark.parametrize("limit",[-1,float("nan"),float("inf")])
def test_invalid_axial_limit(limit):
    with pytest.raises(ValueError,match="Axial"):
        screen([100]*6,beam_axial_limit_m=limit)


def test_wall_selector_requalifies_reserve_and_undersize_and_reports_witness():
    from projects.manipulator.wall_sizing import select_walls
    options = dict(upper_walls_m=[.002,.004], forearm_walls_m=[.002,.004], stress_limit_pa=2e6,
                   tool_limit_m=.0001, limits_nm=[100]*6, target_kg=3., required_reserve_kg=.5,
                   wall_undersize_m=(.0001,.0001), waypoints={"up":[0,math.pi/2,0,0,0,0]})
    baseline = select_walls(**options)
    assert (baseline["selected"]["upper_wall_m"],baseline["selected"]["forearm_wall_m"]) == (.002,.002)
    assert "governing_beam_axial" not in baseline["selected"]
    r = select_walls(**options,beam_axial_limit_m=.34e-6)
    row = r["selected"]
    assert (row["upper_wall_m"],row["forearm_wall_m"]) == (.004,.002)
    witness = row["governing_beam_axial"]
    assert (witness["load_case"],witness["payload_kg"],witness["pose"],witness["endpoint"]) == ("reserve",3.5,"up","both_reduced")
    assert (witness["upper_wall_m"],witness["forearm_wall_m"]) == pytest.approx((.0039,.0019))
    direct = screen([100]*6,3.5,waypoints=options["waypoints"],beam_axial_limit_m=.34e-6,
                    section_overrides={"upper_arm":Section(.08,.06,.0039),"forearm":Section(.07,.05,.0019)})
    assert witness["demand_m"] == pytest.approx(direct["candidate"]["tool_with_beam_axial_strain"]["peak_m"],rel=1e-12)
    near = next(c for c in r["candidates"] if (c["upper_wall_m"],c["forearm_wall_m"]) == (.002,.004))
    assert near["target_payload_passes"] and not near["reserve_case"]["beam_axial_passes"]
    assert near["reserve_case"]["endpoints"]["nominal"]["passes"] and not near["passes"]
    findings = next(x for x in r["tradeoffs"] if (x["upper_wall_m"],x["forearm_wall_m"]) == (.002,.004))["findings"]
    f, = [f for f in findings if f["check"] == "beam_axial"]
    assert f["load_case"] == "reserve" and f["witness"]["endpoint"] == "both_reduced"


def test_wall_selector_axial_allowance_exact_boundary():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.002],forearm_walls_m=[.004],stress_limit_pa=2e6,tool_limit_m=.0001,
                limits_nm=[100]*6,waypoints={"up":[0,math.pi/2,0,0,0,0]})
    r = select_walls(**opts,beam_axial_limit_m=1.)
    demand = r["selected"]["governing_beam_axial"]["demand_m"]
    assert select_walls(**opts,beam_axial_limit_m=demand)["selected"] is not None
    assert select_walls(**opts,beam_axial_limit_m=math.nextafter(demand,0))["selected"] is None


def test_axial_capacity_vertical_hand_solution_and_replayed_threshold():
    arm = build_arm()
    material = get_material(arm.material_id)
    q = {"up":[0,math.pi/2,0,0,0,0],"down":[0,-math.pi/2,0,0,0,0]}
    tol = .3e-6
    opts = dict(waypoints=q,beam_axial_limit_m=tol,tool_mass_kg=.5)
    r = screen([100]*6,3.,**opts,beam_axial_capacity=True)
    interval = r["beam_axial_payload_interval"]
    assert interval["max_constraint"] == "displacement" and interval["max_pose"] == "up"
    spring = sum(link.length_m/(material.axial_modulus_pa()*link.genome.section_properties().area_m2)
                 for link in [arm.link("upper_arm"),arm.link("forearm")])
    zero = screen([100]*6,0.,**opts)["tool_with_beam_axial_strain"]["peak_m"]
    upper = interval["max_payload_kg"]
    assert upper == pytest.approx((tol-zero)/(9.80665*spring),rel=1e-12)
    for scale,passes in [(.99999,True),(1.00001,False)]:
        assert screen([100]*6,upper*scale,**opts)["tool_with_beam_axial_strain"]["passes"] == passes


def test_axial_capacity_cancellation_and_empty_case():
    opts = dict(waypoints={"extended":[0]*6}, beam_axial_limit_m=1e-6, beam_axial_capacity=True)
    no_cancel = screen([100]*6,0.,**opts)["beam_axial_payload_interval"]
    assert not no_cancel["feasible"] and no_cancel["max_payload_kg"] is None
    opts["payload_com_m"] = (-.6,0,0)
    r = screen([100]*6,0.,**opts)
    span = r["beam_axial_payload_interval"]
    assert not r["tool_with_beam_axial_strain"]["passes"] and not span["target_within_interval"]
    assert (span["min_payload_kg"],span["max_payload_kg"]) == pytest.approx((.833898567587,1.25947045794))
    assert screen([100]*6,1.,**opts)["tool_with_beam_axial_strain"]["passes"]
    assert not screen([100]*6,1.3,**opts)["tool_with_beam_axial_strain"]["passes"]


def test_axial_capacity_can_be_torque_limited_and_requires_allowance():
    opts = dict(waypoints={"extended":[0]*6},beam_axial_capacity=True)
    with pytest.raises(ValueError,match="Axial capacity"):
        screen([100]*6,**opts)
    r = screen([100,20,100,100,100,100],**opts,beam_axial_limit_m=.01)
    span = r["beam_axial_payload_interval"]
    assert span["max_payload_kg"] == r["max_payload_kg"]
    assert (span["max_constraint"],span["max_pose"],span["max_joint"]) == ("torque","extended","j2_shoulder")


def test_manufacturing_endpoint_bounds_from_different_thicknesses_and_empty_overlap():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.004],forearm_walls_m=[.004],stress_limit_pa=1e8,tool_limit_m=.001,
                limits_nm=[100]*6,waypoints={"extended":[0]*6},payload_com_m=(-.6,0,0),target_kg=1.,
                required_reserve_kg=.1,wall_undersize_m=(.0004,.0004),beam_axial_capacity=True)
    for tolerance,feasible in [(1e-6,True),(.05e-6,False)]:
        row, = select_walls(**opts,beam_axial_limit_m=tolerance)["candidates"]
        span = row["wall_endpoint_axial_payload_interval"]
        lower,upper = span["lower_witness"],span["upper_witness"]
        assert (lower["endpoint"],upper["endpoint"]) == ("upper_reduced","forearm_reduced")
        assert lower["pose"] == upper["pose"] == "extended"
        assert span["feasible"] == span["target_within_interval"] == span["reserve_within_interval"] == feasible
        assert all(p["beam_axial_payload_interval"]["feasible"] for p in row["endpoints"].values())
        if feasible:
            assert (span["min_payload_kg"],span["max_payload_kg"]) == pytest.approx((.877852425659,1.181898962))
            # Independently evaluate the governing physical stocks just outside both limits.
            for mass,w in [(lower["payload_kg"]-.0001,lower),(upper["payload_kg"]+.0001,upper)]:
                direct = screen(opts["limits_nm"],mass,waypoints=opts["waypoints"],payload_com_m=opts["payload_com_m"],
                                beam_axial_limit_m=tolerance,section_overrides={
                                    "upper_arm":Section(.08,.06,w["upper_wall_m"]),
                                    "forearm":Section(.07,.05,w["forearm_wall_m"])})
                assert not direct["candidate"]["tool_with_beam_axial_strain"]["passes"]
        else:
            assert span["min_payload_kg"] is None and span["max_payload_kg"] is None
            assert lower["payload_kg"] > upper["payload_kg"]
        assert "wall_endpoint_axial_payload_interval" not in row["reserve_case"]


def test_nominal_endpoint_infeasibility_and_unbounded_intersection():
    from projects.manipulator.wall_sizing import select_walls, _wall_axial_interval
    r = select_walls([.004],[.004],1e8,.001,[100]*6,waypoints={"extended":[0]*6},
                     beam_axial_capacity=True,beam_axial_limit_m=1e-6)
    span = r["candidates"][0]["wall_endpoint_axial_payload_interval"]
    assert not span["feasible"] and span["infeasible_witness"]["endpoint"] == "nominal"
    assert span["infeasible_witness"]["pose"] == "extended"
    endpoint = dict(upper_wall_m=.004,forearm_wall_m=.003,beam_axial_payload_interval=dict(feasible=True,
                    min_payload_kg=0.,max_payload_kg=None,min_constraint="nonnegative_payload",min_pose=None))
    unlimited = _wall_axial_interval({"nominal":endpoint},1.,.5)
    assert unlimited["feasible"] and unlimited["max_payload_kg"] is None and unlimited["upper_witness"] is None


def test_max_symmetric_payload_selects_stock_and_preserves_mass_and_reserve_gates():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.003,.004],forearm_walls_m=[.003,.004],stress_limit_pa=1e8,tool_limit_m=.001,
                limits_nm=[100]*6,waypoints={"extended":[0]*6},payload_com_m=(-.6,0,0),target_kg=1.,
                wall_undersize_m=(.0004,.0004),beam_axial_limit_m=1e-6)
    light = select_walls(**opts)["selected"]
    assert (light["upper_wall_m"],light["forearm_wall_m"]) == (.003,.003)
    opts["selection_objective"] = "max-symmetric-payload"
    r = select_walls(**opts)
    winner = r["selection_result"]
    assert (winner["upper_wall_m"],winner["forearm_wall_m"]) == (.004,.004)
    assert winner["symmetric_tolerance_kg"] == pytest.approx(.12214757434147527)
    assert winner["witness"]["endpoint"] == "upper_reduced" and winner["limiting_side"] == "lower"
    capped = select_walls(**opts,link_mass_budget_kg=1.9)["selection_result"]
    assert (capped["upper_wall_m"],capped["forearm_wall_m"]) == (.003,.003)
    assert capped["symmetric_tolerance_kg"] == pytest.approx(.04961523812794777)
    assert select_walls(**opts,link_mass_budget_kg=1.9,required_reserve_kg=.06)["selected"] is None


def test_symmetric_score_unbounded_empty_and_deterministic_tie():
    from projects.manipulator.wall_sizing import _payload_tolerance,_select_candidate
    span = dict(feasible=True,target_within_interval=True,min_payload_kg=.5,max_payload_kg=None,
                lower_witness={"pose":"folded"},upper_witness=None)
    tol = _payload_tolerance(span,1.5)
    assert tol["symmetric_tolerance_kg"] == 1 and tol["limiting_side"] == "lower"
    assert _payload_tolerance(span|{"feasible":False},1.5) is None
    assert _payload_tolerance(span|{"target_within_interval":False},1.5) is None
    items = [dict(passes=True,payload_tolerance=tol,arm_link_mass_kg=m,upper_wall_m=a,forearm_wall_m=b)
             for m,a,b in [(3,.002,.003),(2,.004,.003),(2,.003,.004)]]
    assert _select_candidate(items,[],"max-symmetric-payload") is items[-1]
    assert _select_candidate(items[::-1],[],"max-symmetric-payload") is items[-1]


def test_common_stock_tolerance_uses_worst_payload_center():
    from projects.manipulator.payload_scenarios import compare_scenarios
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.004],forearm_walls_m=[.004],stress_limit_pa=1e8,tool_limit_m=.001,
                limits_nm=[100]*6,waypoints={"extended":[0]*6},target_kg=1.,wall_undersize_m=(.0004,.0004),
                beam_axial_limit_m=1e-6,selection_objective="max-symmetric-payload")
    centers = [("a",[-.6,0,0]),("b",[-.61,0,0])]
    result = compare_scenarios(centers,**opts)
    scores = {n:select_walls(payload_com_m=x,**opts)["selection_result"]["symmetric_tolerance_kg"] for n,x in centers}
    chosen = result["selected"]["payload_tolerance"]
    assert chosen["scenario"] == min(scores,key=scores.get)
    assert chosen["symmetric_tolerance_kg"] == min(scores.values())


def test_symmetric_tolerance_survives_gearbox_reselection_and_cad_export(tmp_path):
    import json
    from projects.manipulator.gearbox_catalog import compare_gearboxes
    from projects.manipulator.payload_scenarios import compare_scenarios
    opts = dict(upper_walls_m=[.003,.004],forearm_walls_m=[.003,.004],stress_limit_pa=1e8,tool_limit_m=.001,
                limits_nm=[100]*6,waypoints={"extended":[0]*6},target_kg=1.,wall_undersize_m=(.0004,.0004),
                beam_axial_limit_m=1e-6,selection_objective="max-symmetric-payload")
    centers = [("counterweight",[-.6,0,0])]
    r = compare_gearboxes(centers,joint="j2_shoulder",gearboxes=[("A",50,.8)],motor_rating_nm=1.,
                          joint_speed_rad_s=1.,motor_limit_rad_s=100.,gearbox_output_ratings=[("A",4.4)],**opts)
    o, = r["options"]
    assert o["common_count"] == 1 and o["selected_stock"]["forearm_wall_m"] == .003
    assert o["selected_stock"]["payload_tolerance"]["symmetric_tolerance_kg"] == pytest.approx(.04961523812794777)
    assert o["selected_stock"]["payload_tolerance"]["witness"]["endpoint"] == "forearm_reduced"
    result = compare_scenarios(centers,export_directory=tmp_path/"arm",**opts)
    manifest = json.loads((tmp_path/"arm"/"manifest.json").read_text())
    assert manifest["selection_objective"] == "max-symmetric-payload"
    assert manifest["selection_result"]["symmetric_tolerance_kg"] == result["selected"]["payload_tolerance"]["symmetric_tolerance_kg"]
    assert manifest["selection_result"]["scenario"] == "counterweight"


def test_full_interval_root_stress_changes_stock_and_replays_signed_corner():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.002,.004],forearm_walls_m=[.002,.004],stress_limit_pa=1e6,tool_limit_m=.001,
                limits_nm=[100]*6,waypoints={"extended":[0]*6},target_kg=1.,wall_undersize_m=(.0001,.0001),
                root_compression_limit_pa=8e5,beam_axial_limit_m=.001,selection_objective="max-symmetric-payload")
    prior = select_walls(**opts)
    assert (prior["selected"]["upper_wall_m"],prior["selected"]["forearm_wall_m"]) == (.002,.002)
    r = select_walls(**opts,capacity_root_stress=True)
    assert (r["selected"]["upper_wall_m"],r["selected"]["forearm_wall_m"]) == (.004,.004)
    thin = r["candidates"][0]
    assert thin["passes"]
    span = thin["wall_endpoint_axial_payload_interval"]
    w = span["upper_witness"]
    assert w["constraint"] == "root_normal_stress" and w["endpoint"] == "upper_reduced"
    assert w["link"] == "upper_arm" and w["pose"] == "extended" and w["stress_side"] == "compression"
    assert span["max_payload_kg"] == pytest.approx(1.187869957251924)
    assert span["root_normal_allowables_pa"] == {"tension":1e6,"compression":8e5}
    arm = build_arm(starting_sections() | {"upper_arm":Section(.08,.06,w["upper_wall_m"]),
                                            "forearm":Section(.07,.05,w["forearm_wall_m"])})
    mat = get_material(arm.material_id)
    for inc in (0.,.001):
        forward = beam_response(arm,opts["waypoints"],mat,span["max_payload_kg"]+inc,0.,(0,0,0),root_corners=True)
        stress = forward["root_corner_stresses_pa"][w["pose"]][w["link"]][w["corner"]]
        if inc:
            assert stress < -8e5
        else:
            assert stress == pytest.approx(-8e5,rel=1e-12)


def test_stress_capacity_empty_constant_corner_has_evidence():
    from projects.manipulator.payload_bending import root_stress_payload_interval
    base = dict(feasible=True,min_payload_kg=0.,max_payload_kg=None)
    corner = {"pose":{"upper_arm":{"+y,+z":-7.}}}
    zero = {"pose":{"upper_arm":{"+y,+z":0.}}}
    result = root_stress_payload_interval(base,corner,zero,10.,compression=6.)
    assert not result["feasible"] and result["pose"] == "pose"
    assert result["stress_witness"] == dict(link="upper_arm",corner="+y,+z",signed_stress_pa=-7.,
                                             stress_side="compression",allowable_pa=6.)


def test_torsional_shear_capacity_bounds_and_cancellation_across_wall_endpoints():
    from projects.manipulator.wall_sizing import select_walls
    tool, payload = (0,0,.1),(0,0,-.1)
    opts = dict(upper_walls_m=[.004],forearm_walls_m=[.004],stress_limit_pa=1e8,tool_limit_m=.01,
                limits_nm=[100]*6,waypoints={"extended":[0]*6},target_kg=1.,wall_undersize_m=(.0004,.0004),
                tool_mass_kg=1.,tool_com_m=tool,payload_com_m=payload,beam_axial_limit_m=.01,
                torsional_shear_limit_pa=5000.,capacity_torsional_shear=True,capacity_root_stress=True,
                selection_objective="max-symmetric-payload")
    row = select_walls(**opts)["selected"]
    span = row["wall_endpoint_axial_payload_interval"]
    w = span["lower_witness"]
    assert w["link"] == "forearm" and w["endpoint"] == "forearm_reduced"
    assert w["constraint"] == "tube_torsional_shear" and w["stress_side"] == "positive"
    assert span["upper_witness"]["stress_side"] == "negative" and "corner" not in w
    assert span["root_normal_allowables_pa"]["tension"] == 1e8 and span["torsional_shear_allowable_pa"] == 5000.
    t = .0036
    median_area = (.07-t)*(.05-t)
    half_width = 5000*2*median_area*t/(9.80665*.1)
    assert (span["min_payload_kg"],span["max_payload_kg"]) == pytest.approx((1-half_width,1+half_width))
    arm = build_arm(starting_sections() | {"forearm":Section(.07,.05,t)})
    mat = get_material(arm.material_id)
    for mass,expected in [(1-half_width,5000.),(1.,0.),(1+half_width,-5000.)]:
        case = beam_response(arm,opts["waypoints"],mat,mass,1.,tool,payload_com_m=payload,tube_torsion=True)
        stress = case["tool_with_tube_torsion"]["poses"]["extended"]["tubes"]["forearm"]["shear_stress_pa"]
        assert stress == pytest.approx(expected,abs=1e-8)
    assert row["payload_tolerance"]["symmetric_tolerance_kg"] == pytest.approx(half_width)


def test_payload_independent_tube_shear_failure_with_zero_target():
    r = screen([100]*6,0.,waypoints={"extended":[0]*6},tool_mass_kg=1.,tool_com_m=(0,0,.1),
               beam_axial_limit_m=.01,beam_axial_shear_limit_pa=1000.)
    span = r["beam_axial_payload_interval"]
    assert not span["feasible"] and span["pose"] == "extended"
    w = span["stress_witness"]
    assert w["signed_stress_pa"] > w["allowable_pa"] == 1000. and w["stress_side"] == "positive"


def test_combined_von_mises_interval_rejects_mass_passing_individual_limits():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.004],forearm_walls_m=[.004],stress_limit_pa=8e5,tool_limit_m=.001,
                limits_nm=[100]*6,target_kg=1.,waypoints={"extended":[0]*6},payload_com_m=(0,0,.4),
                wall_undersize_m=(.0004,.0004),beam_axial_limit_m=.001,torsional_shear_limit_pa=4e5,
                von_mises_limit_pa=8e5,capacity_root_stress=True,capacity_torsional_shear=True)
    prior = select_walls(**opts)["selected"]["wall_endpoint_axial_payload_interval"]
    assert prior["max_payload_kg"] > 2.
    r = select_walls(**opts,capacity_von_mises=True)
    span = r["selected"]["wall_endpoint_axial_payload_interval"]
    w = span["upper_witness"]
    assert span["max_payload_kg"] == pytest.approx(1.8468527076948067)
    assert (w["constraint"],w["link"],w["corner"],w["pose"],w["endpoint"]) == (
            "root_von_mises","forearm","-y,-z","extended","forearm_reduced")
    arm = build_arm(starting_sections() | {"forearm":Section(.07,.05,w["forearm_wall_m"])})
    mat = get_material(arm.material_id)
    for mass in (span["max_payload_kg"],2.):
        data = beam_response(arm,opts["waypoints"],mat,mass,0,(0,0,0),payload_com_m=opts["payload_com_m"],
                             root_corners=True,tube_torsion=True)
        normal = data["root_corner_stresses_pa"]["extended"]["forearm"][w["corner"]]
        shear = data["tool_with_tube_torsion"]["poses"]["extended"]["tubes"]["forearm"]["shear_stress_pa"]
        vm = math.sqrt(normal**2 + 3*shear**2)
        assert abs(normal)<8e5 and abs(shear)<4e5
        if mass == 2.:
            assert vm > 8e5
        else:
            assert vm == pytest.approx(8e5,rel=1e-12)
            assert (normal,shear) == pytest.approx((w["signed_normal_pa"],w["signed_shear_pa"]),rel=1e-12)


def test_von_mises_interior_interval_and_impassable_constant():
    from projects.manipulator.payload_bending import von_mises_payload_interval
    def model(normal,shear):
        return dict(root_corner_stresses_pa={"p":{"tube":{"c":normal}}},
                    tool_with_tube_torsion={"poses":{"p":{"tubes":{"tube":{"shear_stress_pa":shear}}}}})
    base = dict(feasible=True,min_payload_kg=0.,max_payload_kg=None,min_constraint="nonnegative_payload",
                max_constraint=None,min_pose=None,max_pose=None)
    # At p=2 the normal component cancels and constant weighted shear is 3.
    span = von_mises_payload_interval(base,model(-4.,math.sqrt(3.)),model(2.,0.),math.sqrt(10.))
    assert (span["min_payload_kg"],span["max_payload_kg"]) == pytest.approx((1.5,2.5))
    assert span["min_von_mises"]["signed_normal_pa"] == pytest.approx(-1)
    result = von_mises_payload_interval(base,model(7.,0.),model(0.,0.),6.)
    assert not result["feasible"] and result["stress_witness"]["normal_bias_pa"] == 7


def test_column_capacity_johnson_limit_against_hand_geometry_and_force_replay():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.004],forearm_walls_m=[.004],stress_limit_pa=1e8,tool_limit_m=.001,
                limits_nm=[100]*6,waypoints={"up":[0,math.pi/2,0,0,0,0],"down":[0,-math.pi/2,0,0,0,0]},
                target_kg=3.,wall_undersize_m=(.0004,.0004),beam_axial_limit_m=.01,capacity_column=True,
                buckling_k_factors=[2,2],buckling_min_factor=3,buckling_model="johnson-euler")
    span = select_walls(**opts)["selected"]["wall_endpoint_axial_payload_interval"]
    w = span["upper_witness"]
    assert (w["constraint"],w["endpoint"],w["link"],w["pose"],w["model_branch"]) == (
            "column_buckling","forearm_reduced","forearm","up","johnson")
    t = w["forearm_wall_m"]
    arm = build_arm(starting_sections() | {"forearm":Section(.07,.05,t)})
    mat = get_material(arm.material_id)
    link = arm.link("forearm")
    h,b = .07,.05
    area = b*h-(b-2*t)*(h-2*t)
    inertia = (h*b**3-(h-2*t)*(b-2*t)**3)/12
    slender = 2*link.length_m/math.sqrt(inertia/area)
    sy = mat.yield_strength_pa
    critical = area*sy*(1-sy*slender**2/(4*math.pi**2*mat.axial_modulus_pa()))
    fixed = sum(arm.link(n).mass_kg(mat.density_kg_m3) for n in ("forearm","wrist_roll_body","wrist_pitch_body","tool_flange"))
    assert span["max_payload_kg"] == pytest.approx(critical/(3*9.80665)-fixed,rel=1e-12)
    for increment,passes in [(-.1,True),(.1,False)]:
        sample = beam_response(arm,opts["waypoints"],mat,span["max_payload_kg"]+increment,0.,(0,0,0))
        compression = sample["beam_peaks"]["forearm"]["root_axial_compression_n"]
        assert bool(3*compression <= critical) == passes


def test_column_euler_applicability_requires_noncompression_over_interval():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.004],forearm_walls_m=[.004],stress_limit_pa=1e8,tool_limit_m=.001,
                limits_nm=[100]*6,target_kg=3.,beam_axial_limit_m=.01,capacity_column=True,
                buckling_k_factors=[2,2],buckling_model="euler")
    up = select_walls(**opts,waypoints={"up":[0,math.pi/2,0,0,0,0]})["candidates"][0]
    span = up["wall_endpoint_axial_payload_interval"]
    assert not span["feasible"] and span["infeasible_witness"]["model_branch"] is None
    assert span["infeasible_witness"]["pose"] == "up"
    down = select_walls(**opts,waypoints={"down":[0,-math.pi/2,0,0,0,0]})["selected"]
    assert down["wall_endpoint_axial_payload_interval"]["feasible"]
    assert down["wall_endpoint_axial_payload_interval"]["upper_witness"]["constraint"] != "column_buckling"
    with pytest.raises(ValueError,match="buckling K"):
        select_walls(**(opts|{"buckling_k_factors":None}))


def test_plate_interval_critical_root_midline_fiber_and_forward_replay():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.001],forearm_walls_m=[.001],stress_limit_pa=1e8,tool_limit_m=.01,
                limits_nm=[1000]*6,waypoints={"extended":[0]*6},target_kg=3.,wall_undersize_m=(.0001,.0001),
                beam_axial_limit_m=.1,capacity_plate=True,plate_buckling_k=4.,plate_proportional_limit_pa=180e6)
    row = select_walls(**opts)["selected"]
    w = row["wall_endpoint_axial_payload_interval"]["upper_witness"]
    assert (w["constraint"],w["endpoint"],w["pose"],w["link"],w["face"],w["midline_corner"]) == (
            "local_plate_buckling","upper_reduced","extended","upper_arm","+z","-y,+z")
    t = .0009
    arm = build_arm(starting_sections() | {"upper_arm":Section(.08,.06,t),"forearm":Section(.07,.05,.001)})
    mat = get_material(arm.material_id)
    critical = 4*math.pi**2*mat.axial_modulus_pa()/(12*(1-mat.poisson_ratio**2))*(t/(.08-t))**2
    assert w["ideal_critical_pa"] == pytest.approx(critical,rel=1e-12)
    for shift, passes in [(-.01,True),(0.,None),(.01,False)]:
        d = beam_response(arm,opts["waypoints"],mat,w["payload_kg"]+shift,0.,(0,0,0),root_corners=True)
        outer = d["root_corner_stresses_pa"]["extended"]["upper_arm"]
        # Interpolate outer-corner stresses to the chosen median-line corner.
        y,z = -(.08-t)/.08,(.06-t)/.06
        stress = sum(outer[k]*(1+sy*y)*(1+sz*z)/4 for k,sy,sz in [
            ("-y,-z",-1,-1),("-y,+z",-1,1),("+y,-z",1,-1),("+y,+z",1,1)])
        if passes is None:
            assert -stress == pytest.approx(critical,rel=1e-12)
        else:
            assert (-stress <= critical) == passes


def test_plate_applicability_rejects_compression_and_allows_tension():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.001],forearm_walls_m=[.001],stress_limit_pa=1e8,tool_limit_m=.01,
                limits_nm=[1000]*6,target_kg=3.,beam_axial_limit_m=.1,
                capacity_plate=True,plate_buckling_k=4.,plate_proportional_limit_pa=1e6)
    up = select_walls(**opts,waypoints={"up":[0,math.pi/2,0,0,0,0]})["candidates"][0]["wall_endpoint_axial_payload_interval"]
    assert not up["feasible"] and up["infeasible_witness"]["ideal_critical_pa"] > 1e6
    down = select_walls(**opts,waypoints={"down":[0,-math.pi/2,0,0,0,0]})["selected"]["wall_endpoint_axial_payload_interval"]
    assert down["feasible"] and down["upper_witness"]["constraint"] != "local_plate_buckling"


def test_plate_factor_matches_forward_failure_interval_and_tradeoff():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.001],forearm_walls_m=[.001],stress_limit_pa=1e8,tool_limit_m=.01,
                limits_nm=[1000]*6,waypoints={"extended":[0]*6},target_kg=20.,wall_undersize_m=(.0001,.0001),
                beam_axial_limit_m=.1,capacity_plate=True,plate_buckling_k=4.,plate_proportional_limit_pa=180e6)
    default = select_walls(**opts)
    assert default == select_walls(**opts,plate_min_factor=1.)
    r = select_walls(**opts,plate_min_factor=2.)
    assert default["selected"] and r["selected"] is None
    s = r["candidates"][0]
    p = s["endpoints"]["upper_reduced"]["root_plates"]["upper_arm:+z"]
    w = s["wall_endpoint_axial_payload_interval"]["upper_witness"]
    assert p["status"] == "over_design_allowable" and p["allowable_compression_pa"] < p["compression_pa"] < p["ideal_critical_pa"]
    assert w["design_factor"] == 2 and w["allowable_compression_pa"] == p["ideal_critical_pa"]/2
    assert w["payload_kg"] == pytest.approx((p["ideal_critical_pa"]/2-w["compression_bias_pa"])/w["compression_slope_pa_per_kg"])
    finding = next(f for f in r["tradeoffs"][0]["findings"] if f["location"] == "upper_arm:+z")
    assert finding["witness"]["limit"] == p["allowable_compression_pa"]


def test_factoring_does_not_bring_inelastic_plate_into_elastic_range():
    from projects.manipulator.wall_sizing import _plate_checks
    m = get_material(build_arm().material_id)
    sec = Section(.08,.06,.001)
    load = dict(axial_stress_pa=-1e6,normal_gradient_y_pa_m=0.,normal_gradient_z_pa_m=0.)
    p = _plate_checks(sec,load,m,4,10e6,10.)["+z"]
    assert p["ideal_critical_pa"]/10 < 10e6 < p["ideal_critical_pa"]
    assert p["status"] == "outside_elastic_range" and p["allowable_compression_pa"] == 0.
    tension = _plate_checks(sec,load|{"axial_stress_pa":1e6},m,4,10e6,10.)["+z"]
    assert tension["status"] == "no_compression" and tension["qualifies"]


@pytest.mark.parametrize("factor",[.99,True,float("nan"),float("inf")])
def test_invalid_plate_design_factor(factor):
    from projects.manipulator.wall_sizing import select_walls
    with pytest.raises(ValueError,match="Plate design factor"):
        select_walls([.001],[.001],1e8,.01,[100]*6,plate_min_factor=factor)


def test_plate_factor_selects_heavier_upper_wall_at_fixed_payload():
    from projects.manipulator.wall_sizing import select_walls

    options = dict(upper_walls_m=[.001, .0012], forearm_walls_m=[.001, .0012],
                   stress_limit_pa=1e8, tool_limit_m=.01, limits_nm=[1000]*6,
                   waypoints={"extended": [0]*6}, target_kg=20., wall_undersize_m=(.0001, .0001),
                   beam_axial_limit_m=.1, capacity_plate=True, plate_buckling_k=4.,
                   plate_proportional_limit_pa=180e6)
    baseline = select_walls(**options)["selected"]
    factored = select_walls(**options, plate_min_factor=2.)
    selected = factored["selected"]
    assert (baseline["upper_wall_m"], baseline["forearm_wall_m"]) == (.001, .001)
    assert (selected["upper_wall_m"], selected["forearm_wall_m"]) == (.0012, .001)
    assert selected["arm_link_mass_kg"] - baseline["arm_link_mass_kg"] == pytest.approx(.02795598443)
    assert selected["endpoints"]["both_reduced"]["peak_tool_displacement_m"] == pytest.approx(.0008098130283)
    for row in factored["candidates"]:
        if row["upper_wall_m"] == .001:
            plate = row["endpoints"]["upper_reduced"]["root_plates"]["upper_arm:+z"]
            assert not row["passes"] and plate["status"] == "over_design_allowable"
        else:
            assert row["passes"] and selected["arm_link_mass_kg"] <= row["arm_link_mass_kg"]


def test_selected_displacement_headroom_changes_stock_at_same_payload():
    from projects.manipulator.wall_sizing import select_walls

    opts = dict(upper_walls_m=[.001, .0012], forearm_walls_m=[.001, .0012],
                stress_limit_pa=1e8, limits_nm=[1000]*6, waypoints={"extended": [0]*6},
                target_kg=20., wall_undersize_m=(.0001, .0001), plate_min_factor=2.,
                plate_buckling_k=4., plate_proportional_limit_pa=180e6)
    for limit, forearm, expected in [(.00085, .001, .0008098130283),
                                     (.00080, .0012, .0007533429671)]:
        r = select_walls(**opts, tool_limit_m=limit)
        s = r["selected"]
        assert (s["upper_wall_m"], s["forearm_wall_m"]) == (.0012, forearm)
        h = r["selected_tool_displacement_headroom"]
        assert h["limit_m"] == limit and h["demand_m"] == pytest.approx(expected)
        assert h["headroom_m"] == pytest.approx(limit - expected)
        assert h["witness"] == dict(load_case="target", payload_kg=20., endpoint="both_reduced", pose="extended")
        assert h["demand_m"] == max(e["peak_tool_displacement_m"] for e in s["endpoints"].values())

    reserve = select_walls(**(opts | dict(target_kg=19., required_reserve_kg=1.)), tool_limit_m=.0008)
    h = reserve["selected_tool_displacement_headroom"]
    assert h["witness"]["load_case"] == "reserve" and h["witness"]["payload_kg"] == 20.
    assert h["demand_m"] == pytest.approx(.0007533429671)


def test_closest_displacement_only_miss_excludes_overbudget_or_other_failures():
    from projects.manipulator.wall_sizing import select_walls

    opts = dict(upper_walls_m=[.001, .0012], forearm_walls_m=[.001, .0012],
                stress_limit_pa=1e8, limits_nm=[1000]*6, waypoints={"extended": [0]*6},
                target_kg=19., required_reserve_kg=1., tool_limit_m=.00075,
                wall_undersize_m=(.0001, .0001), plate_min_factor=2.,
                plate_buckling_k=4., plate_proportional_limit_pa=180e6)
    for budget, forearm, reduction in [(None, .0012, .0000033429671), (1.38, .001, .0000598130283)]:
        r = select_walls(**opts, link_mass_budget_kg=budget)
        assert r["selected"] is None
        miss = r["closest_displacement_only_miss"]
        assert (miss["upper_wall_m"], miss["forearm_wall_m"]) == (.0012, forearm)
        assert miss["required_reduction_m"] == pytest.approx(reduction)
        assert miss["demand_m"] == pytest.approx(miss["limit_m"] + reduction)
        assert miss["witness"] == dict(load_case="reserve", payload_kg=20., endpoint="both_reduced", pose="extended")
    assert select_walls(**opts, link_mass_budget_kg=1.37)["closest_displacement_only_miss"] is None
