"""Catalog tube sizing against structural and actuator limits."""
import json
import math
import subprocess
import sys

import pytest

from projects.manipulator.wall_sizing import select_walls


KW = dict(stress_limit_pa=1.32e6, tool_limit_m=60e-6, limits_nm=[10,32,21,5,8,5],
          target_kg=3., tool_mass_kg=.5, tool_com_m=(.08,.04,0.))


def test_lightest_pair_on_unsorted_catalog_and_independent_mass_difference():
    report = select_walls([.004, .002, .003], [.003, .002, .004, .003], **KW)
    chosen = report["selected"]
    assert len(report["candidates"]) == 9
    assert chosen["upper_wall_m"] == chosen["forearm_wall_m"] == .003
    assert chosen["peak_tool_bending_m"] == pytest.approx(58.813e-6, rel=2e-5)
    assert chosen["peak_root_stress_pa"] == pytest.approx(1.312e6, rel=1e-4)
    pairs = {(r["upper_wall_m"], r["forearm_wall_m"]): r for r in report["candidates"]}
    thin_forearm = pairs[.004, .002]
    assert thin_forearm["bending_passes"] and not thin_forearm["stress_passes"]
    assert thin_forearm["stress_link"] == "forearm"
    # Increasing forearm wall alone adds the aluminum volume of the lost cavity.
    from projects.manipulator.spec import SPEC
    dm = ((.07 - .006)*(.05 - .006) - (.07 - .008)*(.05 - .008))*SPEC.forearm_m*2670.
    assert pairs[.003, .004]["arm_link_mass_kg"] - chosen["arm_link_mass_kg"] == pytest.approx(dm)
    assert chosen["arm_link_mass_kg"] == min(r["arm_link_mass_kg"] for r in pairs.values() if r["passes"])


def test_torque_and_displacement_can_each_exclude_a_structurally_valid_candidate():
    for override, failed in (({"limits_nm": [.1]*6}, "torque_passes"),
                             ({"tool_limit_m": 1e-6}, "bending_passes")):
        report = select_walls([.004], [.004], **(KW | override))
        assert report["selected"] is None and report["candidates"][0]["stress_passes"]
        assert not report["candidates"][0][failed]


@pytest.mark.parametrize("gauges", [[], [0.], [.0001]*9, [float("nan")], [.05]])
def test_invalid_gauge(gauges):
    with pytest.raises(ValueError, match="gauge"):
        select_walls([.004], gauges, **KW)


def test_wall_catalog_cli_runs():
    result = subprocess.check_output([sys.executable, "-m", "projects.manipulator.wall_sizing",
                                      "--upper-walls-m", ".004", "--forearm-walls-m", ".004",
                                      "--stress-limit-pa", "1e7", "--tool-limit-m", ".001",
                                      "--limits-nm", "10", "32", "21", "5", "8", "5"])
    assert json.loads(result)["selected"]["passes"]


def test_wall_undersize_replays_each_discrete_geometry_and_changes_selection():
    r = select_walls([.003, .004], [.003], wall_undersize_m=(.0002, .0002), **KW)
    rejected, chosen = r["candidates"]
    assert rejected["endpoints"]["nominal"]["passes"] and not rejected["passes"]
    assert not rejected["stress_passes"] and not rejected["bending_passes"]
    assert set(rejected["failed_endpoints"]) == {"upper_reduced", "forearm_reduced", "both_reduced"}
    assert r["selected"] == chosen and chosen["upper_wall_m"] == .004
    for name, point in rejected["endpoints"].items():
        exact = select_walls([point["upper_wall_m"]], [point["forearm_wall_m"]], **KW)
        assert point == exact["candidates"][0]
        if name != "nominal":
            assert point["arm_link_mass_kg"] < rejected["arm_link_mass_kg"]
    # The upper-only reduction has higher stress than simultaneous thinning.
    assert rejected["endpoints"]["upper_reduced"]["peak_root_stress_pa"] > (
        rejected["endpoints"]["both_reduced"]["peak_root_stress_pa"])


def test_only_forearm_tolerance_has_two_unique_endpoints():
    row = select_walls([.004], [.003], wall_undersize_m=(0., .0002), **KW)["selected"]
    assert set(row["endpoints"]) == {"nominal", "forearm_reduced"}


@pytest.mark.parametrize("loss", [(-.001, 0.), (.004, 0.), (0., float("nan")), (0.,)])
def test_invalid_wall_undersize(loss):
    with pytest.raises(ValueError, match="undersize"):
        select_walls([.004], [.003], wall_undersize_m=loss, **KW)


def test_joint_compliance_changes_wall_selection_at_manufacturing_endpoints():
    rates = [20000, 90000, 30000, 15000, 15000, 10000]
    args = KW | dict(stress_limit_pa=2e6, tool_limit_m=.0005, wall_undersize_m=(.0002, .0002))
    rigid = select_walls([.003, .004], [.003, .004], **args)
    soft = select_walls([.003, .004], [.003, .004], **args, joint_stiffness_nm_rad=rates)
    assert rigid["selected"]["upper_wall_m"] == rigid["selected"]["forearm_wall_m"] == .003
    assert (soft["selected"]["upper_wall_m"], soft["selected"]["forearm_wall_m"]) == (.004, .003)
    thin = soft["candidates"][0]
    assert thin["bending_passes"] and thin["torque_passes"] and thin["stress_passes"]
    assert not thin["displacement_passes"] and not thin["passes"]
    assert thin["endpoints"]["nominal"]["peak_tool_displacement_m"] == pytest.approx(499.4194e-6)
    end = thin["endpoints"]["both_reduced"]
    assert end["peak_tool_displacement_m"] == pytest.approx(502.2571e-6)
    assert end["displacement_pose"] == "extended"
    assert end["peak_tool_bending_m"] == rigid["candidates"][0]["endpoints"]["both_reduced"]["peak_tool_bending_m"]
    assert set(soft["joint_stiffness_nm_rad"].values()) == set(rates)


@pytest.mark.parametrize("rates", [[10000.]*5, [10000.]*5 + [0.]])
def test_wall_selector_rejects_invalid_joint_stiffness(rates):
    with pytest.raises(ValueError, match="stiffness"):
        select_walls([.003], [.003], joint_stiffness_nm_rad=rates, **KW)


def test_orientation_qualifies_tube_catalog_and_each_manufacturing_endpoint():
    args = KW | dict(stress_limit_pa=2e6, tool_limit_m=.00055, wall_undersize_m=(.0002, .0002),
                     joint_stiffness_nm_rad=[20000, 90000, 30000, 15000, 15000, 10000])
    report = select_walls([.003, .004], [.003, .004], tool_rotation_limit_rad=.001335, **args)
    chosen = report["selected"]
    assert (chosen["upper_wall_m"], chosen["forearm_wall_m"]) == (.004, .003)
    rejected = report["candidates"][1]
    assert rejected["torque_passes"] and rejected["displacement_passes"] and rejected["stress_passes"]
    assert rejected["endpoints"]["nominal"]["rotation_passes"] and not rejected["rotation_passes"]
    assert max(r["peak_tool_rotation_rad"] for r in rejected["endpoints"].values()) == pytest.approx(.001337173)
    assert chosen["rotation_pose"] == "extended"


@pytest.mark.parametrize("k", [None, [20000, 90000, 30000, 15000, 15000, 10000]])
def test_tool_rotation_increment_matches_integrated_horizontal_bending_moment(k):
    from core.assembly import STANDARD_GRAVITY
    from core.materials import get_material
    from projects.manipulator.spec import SPEC
    # Unit additional point payload changes beam slopes by integral M(x)/(EI) dx.
    reach = SPEC.reach_check_m()
    arm_length, fore_length = SPEC.upper_arm_m, SPEC.forearm_m
    modulus = get_material(SPEC.materials["link"]).axial_modulus_pa()
    integral = 0.
    for x, length, h, w in ((0., arm_length, .08, .06), (arm_length, fore_length, .07, .05)):
        second_moment = (w*h**3 - (w-.008)*(h-.008)**3)/12
        integral += length*(reach - x - length/2)/(modulus*second_moment)
    if k is not None:
        wrist_lever = reach - arm_length - fore_length - SPEC.wrist_spacing_m
        integral += reach/k[1] + (reach-arm_length)/k[2] + wrist_lever/k[4]
    angles = []
    for mass in (0., 1.):
        args = KW | dict(target_kg=mass, waypoints={"extended": [0.]*6}, joint_stiffness_nm_rad=k,
                         tool_rotation_limit_rad=.1)
        angles.append(select_walls([.004], [.004], **args)["candidates"][0]["rotation_world_rad"])
    delta = [b-a for a, b in zip(*angles)]
    assert delta == pytest.approx([0., 0., -STANDARD_GRAVITY*integral], abs=2e-13)


def test_invalid_rotation_tolerance():
    with pytest.raises(ValueError, match="rotation"):
        select_walls([.004], [.004], tool_rotation_limit_rad=float("nan"), **KW)


def test_planar_bending_ignores_roll_and_resolves_oblique_boresight():
    args = KW | dict(waypoints={"reach": [0.]*6}, tool_rotation_limit_rad=.1,
                     joint_stiffness_nm_rad=[20000, 90000, 30000, 15000, 15000, 10000])
    for axis, factor in (([0, 0, 7], 0.), ([3, 0, 0], 1.), ([-2, 0, -2], 2**-.5)):
        result = select_walls([.004], [.004], **args, pointing_axis=axis, pointing_limit_rad=.1)
        row = result["candidates"][0]
        assert row["peak_pointing_error_rad"] == pytest.approx(factor * row["peak_tool_rotation_rad"])
        assert row["pointing_pose"] == "reach"


def test_pointing_uses_tool_frame_in_spatial_pose_and_combines_with_rotation_limit():
    import numpy as np
    from core.assembly import forward_kinematics
    from projects.manipulator.arm import build_arm
    q = [.4, -.35, .27, .8, -.5, .7]
    out = select_walls([.004], [.004], **(KW | dict(waypoints={"spatial": q})),
                       tool_rotation_limit_rad=0., pointing_axis=[0., 1., 0.], pointing_limit_rad=.1)
    row = out["candidates"][0]
    world_axis = forward_kinematics(build_arm(), q).tool[:3, 1]
    expected = np.linalg.norm(np.cross(row["rotation_world_rad"], world_axis))
    assert row["peak_pointing_error_rad"] == pytest.approx(expected)
    assert row["pointing_passes"] and not row["rotation_passes"] and out["selected"] is None


def test_pointing_manufacturing_endpoint_can_change_gauge_selection():
    args = KW | dict(stress_limit_pa=2e6, tool_limit_m=.00055, wall_undersize_m=(.0002, .0002),
                     joint_stiffness_nm_rad=[20000, 90000, 30000, 15000, 15000, 10000])
    out = select_walls([.003, .004], [.003, .004], **args, pointing_axis=(1, 0, 1), pointing_limit_rad=.00095)
    row = out["candidates"][0]
    assert row["endpoints"]["nominal"]["pointing_passes"] and not row["pointing_passes"]
    assert out["selected"]["upper_wall_m"] == .003 and out["selected"]["forearm_wall_m"] == .004


@pytest.mark.parametrize("kwargs", [dict(pointing_axis=[0, 0, 1]), dict(pointing_limit_rad=.01),
                                    dict(pointing_axis=[0]*3, pointing_limit_rad=.01),
                                    dict(pointing_axis=[0, 1, 0], pointing_limit_rad=-1.)])
def test_invalid_pointing_inputs(kwargs):
    with pytest.raises(ValueError, match="pointing"):
        select_walls([.004], [.004], **KW, **kwargs)


def test_target_plane_formula_matches_exact_ray_plane_first_variation():
    import numpy as np
    from core.assembly import forward_kinematics
    from projects.manipulator.arm import build_arm
    from projects.manipulator.payload import screen
    q = [.4, -.35, .27, .8, -.5, .7]
    axis = np.array([1., 2., -1.])/np.sqrt(6.)
    r = select_walls([.004], [.004], **(KW | dict(waypoints={"p": q})), pointing_axis=axis,
                     standoff_m=.3, target_offset_limit_m=.1, tool_rotation_limit_rad=.1)
    row = r["candidates"][0]
    from projects.manipulator.arm import starting_sections
    beam = screen(KW["limits_nm"], target_kg=3., tool_mass_kg=.5, tool_com_m=(.08,.04,0),
                  waypoints={"p": q}, section_overrides=starting_sections())["candidate"]["tool_bending"]["poses"]["p"]
    frame = forward_kinematics(build_arm(), q).tool[:3, :3]
    n = frame @ axis
    t, rot = np.array(beam["total_world_m"]), np.array(beam["rotation_world_rad"])
    def intersection(epsilon):
        angle = epsilon * np.linalg.norm(rot)
        k = rot / np.linalg.norm(rot)
        ray = n*np.cos(angle) + np.cross(k, n)*np.sin(angle) + k*(k @ n)*(1-np.cos(angle))
        origin = epsilon*t
        return origin + ray*((.3 - origin @ n)/(ray @ n))
    expected = frame.T @ ((intersection(.01)-intersection(-.01))/.02)
    assert row["target_offset_tool_m"] == pytest.approx(expected, abs=1e-13)
    assert np.dot(row["target_offset_tool_m"], axis) == pytest.approx(0., abs=1e-15)


def test_plane_error_cancellation_with_reversed_axis_and_zero_distance():
    args = KW | dict(waypoints={"reach": [0.]*6})
    def error(axis, length):
        return select_walls([.004], [.004], **args, pointing_axis=axis,
                            standoff_m=length, target_offset_limit_m=.1)["candidates"][0]["peak_target_offset_m"]
    nominal = error([1,0,0], 0.)
    assert error([-1,0,0], .1) < nominal < error([1,0,0], .1)
    assert error([0,1,0], 0.) == pytest.approx(0., abs=1e-14)


def test_standoff_gate_selects_gauge_across_four_endpoints():
    args = KW | dict(stress_limit_pa=2e6, tool_limit_m=.00055, wall_undersize_m=(.0002, .0002),
                     joint_stiffness_nm_rad=[20000, 90000, 30000, 15000, 15000, 10000])
    out = select_walls([.003,.004], [.003,.004], **args, pointing_axis=(1,0,1),
                       standoff_m=.3, target_offset_limit_m=.000782)
    thin = out["candidates"][1]
    assert thin["endpoints"]["nominal"]["target_passes"] and not thin["target_passes"]
    assert out["selected"]["upper_wall_m"] == .004 and out["selected"]["forearm_wall_m"] == .003


@pytest.mark.parametrize("args", [dict(standoff_m=.2), dict(target_offset_limit_m=.001),
                                  dict(standoff_m=-1., target_offset_limit_m=.1),
                                  dict(standoff_m=.2, target_offset_limit_m=float("nan"))])
def test_invalid_standoff_inputs(args):
    with pytest.raises(ValueError, match="standoff"):
        select_walls([.004], [.004], **KW, pointing_axis=(1,0,0), **args)


@pytest.mark.parametrize("axis,governs", [([1,0,1], .4), ([-1,0,-1], .1)])
def test_standoff_interval_bounds_all_sampled_interiors_in_both_directions(axis, governs):
    args = KW | dict(waypoints={"extended": [0.]*6, "rotated": [.4,-.35,.27,.8,-.5,.7]},
                     pointing_axis=axis, target_offset_limit_m=.1)
    interval = select_walls([.004], [.003], **args, standoff_range_m=(.1,.4))["candidates"][0]
    assert interval["governing_standoff_m"] == governs
    for d in (.1, .16, .25, .35, .4):
        scalar = select_walls([.004], [.003], **args, standoff_m=d)["candidates"][0]
        assert scalar["peak_target_offset_m"] <= interval["peak_target_offset_m"]
        if d == governs:
            assert scalar["target_pose"] == interval["target_pose"]
            assert scalar["target_offset_tool_m"] == interval["target_offset_tool_m"]


def test_range_can_reject_single_distance_candidate_and_preserves_point_interval():
    args = KW | dict(stress_limit_pa=2e6, tool_limit_m=.00055, wall_undersize_m=(.0002,.0002),
                     joint_stiffness_nm_rad=[20000,90000,30000,15000,15000,10000],
                     pointing_axis=(1,0,1), target_offset_limit_m=.000875)
    single = select_walls([.003,.004], [.003], **args, standoff_m=.3)
    degenerate = select_walls([.003,.004], [.003], **args, standoff_range_m=(.3,.3))
    assert single["selected"] == degenerate["selected"] and single["selected"]["upper_wall_m"] == .003
    ranged = select_walls([.003,.004], [.003], **args, standoff_range_m=(.1,.4))
    assert ranged["selected"]["upper_wall_m"] == .004
    assert max(p["peak_target_offset_m"] for p in ranged["selected"]["endpoints"].values()) == pytest.approx(.000869765)


@pytest.mark.parametrize("kw", [dict(standoff_range_m=(.3,.1)), dict(standoff_range_m=(-.1,.2)),
                               dict(standoff_range_m=(.1,float("nan"))),
                               dict(standoff_range_m=(.1,.2), standoff_m=.2)])
def test_invalid_standoff_interval(kw):
    with pytest.raises(ValueError, match="[Ss]tandoff"):
        select_walls([.004], [.004], **KW, pointing_axis=(1,0,0), target_offset_limit_m=.1, **kw)


def test_closed_tube_twist_from_eccentric_weight_sets_a_new_gauge_requirement():
    from core.assembly import STANDARD_GRAVITY
    from core.materials import get_material
    from projects.manipulator.spec import SPEC
    kwargs = dict(stress_limit_pa=2e6, tool_limit_m=.001, limits_nm=[10,40,25,5,10,5],
                  tool_mass_kg=1., tool_com_m=(0.,0.,.12), pointing_axis=(0,0,1), pointing_limit_rad=22e-6)
    r = select_walls([.003,.004], [.003,.004], **kwargs, tube_torsion=True)
    chosen = r["selected"]
    assert (chosen["upper_wall_m"], chosen["forearm_wall_m"]) == (.003,.004)
    assert not r["candidates"][0]["pointing_passes"]
    torque = .12 * STANDARD_GRAVITY
    twist = 0.
    for link, h, w, t, length in (("upper_arm", .08,.06,.003,SPEC.upper_arm_m),
                                  ("forearm", .07,.05,.004,SPEC.forearm_m)):
        area = (h-t)*(w-t)
        data = chosen["tube_torsion_by_pose"]["extended"][link]
        assert data["axial_torque_nm"] == pytest.approx(torque)
        assert 2*area*t*data["shear_stress_pa"] == pytest.approx(torque)
        # Integrate the wall shear strain around the median-line perimeter.
        strain = data["shear_stress_pa"]/get_material(SPEC.materials["link"]).shear_modulus_pa
        turn = strain*2*(h+w-2*t)*length/(2*area)
        assert data["twist_rad"] == pytest.approx(turn)
        twist += turn
    assert chosen["peak_pointing_error_rad"] == pytest.approx(twist)
    assert chosen["pointing_pose"] == "extended"
    rigid = select_walls([.003,.004], [.003,.004], **kwargs)
    assert rigid["selected"]["upper_wall_m"] == rigid["selected"]["forearm_wall_m"] == .003


def test_torsion_rotates_downstream_offset_in_bent_pose_and_changes_sign_with_load_offset():
    import numpy as np
    from core.assembly import forward_kinematics, transform_point
    from projects.manipulator.arm import build_arm
    from projects.manipulator.payload import screen
    arm = build_arm()
    q = [0., .2, -.8, 0., .6, 0.]
    pose = forward_kinematics(arm, q)
    contributions = []
    for z in (-.12, .12):
        r = screen([100.]*6, tool_mass_kg=1., tool_com_m=(0.,0.,z), waypoints={"bent":q},
                   report_tube_torsion=True, joint_stiffness_nm_rad=[20000.]*6)
        row = r["tool_with_tube_torsion"]["poses"]["bent"]
        correction = np.zeros(3)
        for name, tube in row["tubes"].items():
            frame = pose.link_transforms[name]
            end = transform_point(frame, (arm.link(name).length_m,0.,0.))
            correction += np.cross(frame[:3,0]*tube["twist_rad"], pose.tool_position()-end)
        assert row["torsion_displacement_world_m"] == pytest.approx(correction, abs=1e-14)
        reference = r["tool_with_joint_compliance"]["poses"]["bent"]["total_world_m"]
        assert np.asarray(row["total_world_m"]) - reference == pytest.approx(correction, abs=1e-14)
        contributions.append(correction)
    assert np.linalg.norm(contributions[0]) > 1e-8
    assert contributions[0] == pytest.approx(-contributions[1], abs=1e-14)


def test_torsional_shear_gate_checks_reduced_wall_and_remains_independent_of_orientation():
    args = dict(stress_limit_pa=2e6, tool_limit_m=.001, limits_nm=[10,40,25,5,10,5],
                target_kg=3., tool_mass_kg=1., tool_com_m=(0.,0.,.12), wall_undersize_m=(.0002,.0002),
                tool_rotation_limit_rad=.01)
    result = select_walls([.003], [.003,.004], torsional_shear_limit_pa=64000., **args)
    thin, thick = result["candidates"]
    assert thin["rotation_passes"] and thin["stress_passes"] and thin["displacement_passes"]
    assert not thin["passes"] and not thin["shear_passes"]
    assert thin["endpoints"]["nominal"]["shear_passes"]
    corner = thin["endpoints"][thin["governing_shear_endpoint"]]
    assert corner["shear_link"] == "forearm" and corner["shear_pose"] == "extended"
    from core.assembly import STANDARD_GRAVITY
    assert corner["peak_torsional_shear_pa"] == pytest.approx(
        .12*STANDARD_GRAVITY/(2*(.07-.0028)*(.05-.0028)*.0028))
    assert result["selected"] == thick
    assert result["displacement_model"] == "tube bending"
    assert thick["peak_tool_displacement_m"] == select_walls([.003], [.004], **args)["selected"]["peak_tool_displacement_m"]


def test_signed_shear_reversal_and_inclusive_bound():
    args = dict(stress_limit_pa=2e6, tool_limit_m=.001, limits_nm=[10,40,25,5,10,5],
                tool_mass_kg=1., waypoints={"reach": [0.]*6})
    def run(z, cap):
        return select_walls([.003], [.003], **args, tool_com_m=(0.,0.,z), torsional_shear_limit_pa=cap)["candidates"][0]
    positive = run(.12, 1e6)
    negative = run(-.12, positive["peak_torsional_shear_pa"])
    assert negative["signed_torsional_shear_pa"] == pytest.approx(-positive["signed_torsional_shear_pa"])
    assert negative["shear_passes"]
    assert run(0., 0.)["shear_passes"]


@pytest.mark.parametrize("cap", [-1., float("nan"), float("inf")])
def test_invalid_torsional_shear_limit(cap):
    with pytest.raises(ValueError, match="shear"):
        select_walls([.004], [.004], torsional_shear_limit_pa=cap, **KW)


def test_von_mises_pairs_normal_and_shear_at_same_root_pose():
    import math
    qs = {"extended":[0.]*6, "spatial":[.4,-.35,.27,.8,-.5,.7]}
    r = select_walls([.003], [.003], 3e6, .005, [100.]*6, tool_mass_kg=1., tool_com_m=(0.,0.,.12),
                     waypoints=qs, torsional_shear_limit_pa=1e6, von_mises_limit_pa=1.46e6)["candidates"][0]
    assert (r["shear_link"], r["shear_pose"]) == ("forearm", "spatial")
    assert (r["von_mises_link"], r["von_mises_pose"]) == ("upper_arm", "extended")
    # Pairing separately maximized components would spuriously fail this limit.
    assert math.hypot(r["peak_root_stress_pa"], 3**.5*r["peak_torsional_shear_pa"]) > 1.46e6
    assert r["von_mises_passes"] and r["passes"]
    expected = max((s["root_normal_stress_pa"]**2 + 3*s["shear_stress_pa"]**2)**.5
                   for tubes in r["tube_torsion_by_pose"].values() for s in tubes.values())
    assert r["peak_root_von_mises_pa"] == pytest.approx(expected)


def test_combined_stress_at_manufacturing_endpoint_can_reject_otherwise_passing_pair():
    r = select_walls([.003,.004], [.003], 1.6e6, .001, [10,40,25,5,10,5], tool_mass_kg=1.,
                     tool_com_m=(0.,0.,.12), wall_undersize_m=(.0002,.0002), torsional_shear_limit_pa=70000.,
                     von_mises_limit_pa=1.541e6, tool_rotation_limit_rad=.01)
    thin = r["candidates"][0]
    assert thin["endpoints"]["nominal"]["von_mises_passes"] and not thin["passes"]
    assert thin["stress_passes"] and thin["shear_passes"] and thin["rotation_passes"]
    worst = thin["endpoints"][thin["governing_von_mises_endpoint"]]
    assert worst["peak_root_von_mises_pa"] == pytest.approx(1542168.978)
    assert r["selected"]["upper_wall_m"] == .004


@pytest.mark.parametrize("cap", [-1., float("nan"), float("inf")])
def test_invalid_von_mises_limit(cap):
    with pytest.raises(ValueError, match="von Mises"):
        select_walls([.004], [.004], **KW, von_mises_limit_pa=cap)


def test_principal_allowables_select_separate_poses_and_match_tensor_eigenvalues():
    import numpy as np
    poses = {"raised": [0,.9,0,0,0,0], "lowered": [0,-.9,0,0,0,0]}
    r = select_walls([.003,.004], [.003], 3e6, .002, [100.]*6, waypoints=poses,
                     tool_mass_kg=1., tool_com_m=(0,0,.12), principal_tension_limit_pa=.99e6,
                     principal_compression_limit_pa=1.02e6)
    thin = r["candidates"][0]
    assert not thin["principal_tension"]["passes"] and thin["principal_compression"]["passes"]
    assert thin["principal_tension"]["pose"] == "lowered"
    assert thin["principal_compression"]["pose"] == "raised"
    assert r["selected"]["upper_wall_m"] == .004
    for tubes in thin["tube_torsion_by_pose"].values():
        for tube in tubes.values():
            shear = tube["shear_stress_pa"]
            for kind, corner, pick in (("tension","max",1), ("compression","min",0)):
                sigma = tube[f"root_normal_{corner}_pa"]
                expected = np.linalg.eigvalsh([[sigma,shear],[shear,0.]])[pick]
                assert tube[f"principal_{kind}_pa"] == pytest.approx(expected)


def test_single_principal_gate_governs_reduced_wall_and_emits_json():
    r = select_walls([.003], [.003], 3e6, .002, [100.]*6, tool_mass_kg=1., tool_com_m=(0,0,.12),
                     principal_compression_limit_pa=1.5e6, wall_undersize_m=(.0002,.0002))
    row = r["candidates"][0]
    assert row["endpoints"]["nominal"]["passes"] and not row["passes"]
    assert row["principal_compression"]["signed_pa"] < -1.5e6
    assert "principal_tension" not in row
    json.dumps(r, allow_nan=False)


@pytest.mark.parametrize("kw", [dict(principal_tension_limit_pa=-1.), dict(principal_compression_limit_pa=float("inf"))])
def test_bad_principal_allowable(kw):
    with pytest.raises(ValueError, match="Principal stress"):
        select_walls([.004], [.004], **KW, **kw)


def test_euler_screen_withholds_short_column_factor_and_separates_tension():
    import math
    from core.assembly import STANDARD_GRAVITY
    args = KW | dict(waypoints={"up":[0,.9,0,0,0,0], "down":[0,-.9,0,0,0,0]},
                     buckling_k_factors=(2.,2.), tool_mass_kg=1., tool_com_m=(0,0,.12))
    a = select_walls([.003], [.003], **args)["candidates"][0]
    b = select_walls([.003], [.003], **(args | dict(target_kg=4.)))["candidates"][0]
    assert a["buckling_qualifies"] is False and not a["passes"]
    for link, column in a["columns"].items():
        assert column["status"] == "outside_elastic_range" and column["elastic_load_factor"] is None
        assert column["pose"] == "up" and column["slenderness"] < column["transition_slenderness"]
        assert b["columns"][link]["compression_n"] - column["compression_n"] == pytest.approx(
            STANDARD_GRAVITY * math.sin(.9))
    down = select_walls([.003], [.003], **(args | dict(waypoints={"down":[0,-.9,0,0,0,0]})))["candidates"][0]
    assert down["buckling_qualifies"] and all(c["status"] == "no_compression" for c in down["columns"].values())


def test_slender_column_weak_axis_formula_and_effective_length_scaling():
    import math
    from core.materials import get_material
    from projects.manipulator.arm import Section
    from projects.manipulator.spec import SPEC
    from projects.manipulator.wall_sizing import _column_check
    section = Section(.08,.06,.003)
    material = get_material(SPEC.materials["link"])
    l, force = 3., 1000.
    i_weak = (.08*.06**3 - .074*.054**3)/12.
    critical = math.pi**2 * material.axial_modulus_pa() * i_weak/l**2
    a = _column_check(section, material, l, 1., force, 1.)
    b = _column_check(section, material, l, 2., force, 2.*critical/force)
    assert a["status"] == "passes"
    assert a["elastic_load_factor"] == pytest.approx(critical/force)
    assert b["status"] == "below_required_factor"
    assert b["elastic_load_factor"] == pytest.approx(critical/(4*force))


@pytest.mark.parametrize("opts", [dict(buckling_k_factors=(0.,1.)), dict(buckling_k_factors=(1.,)),
                                   dict(buckling_min_factor=2.), dict(buckling_k_factors=(1.,1.),buckling_min_factor=.5)])
def test_invalid_column_parameters(opts):
    with pytest.raises(ValueError, match="buckling"):
        select_walls([.004], [.004], **KW, **opts)


def test_johnson_transition_matches_euler_and_material_yield_limit():
    import math
    from projects.manipulator.wall_sizing import _column_check
    from projects.manipulator.arm import Section
    from core.materials import get_material
    material = get_material("alsi10mg_slm")
    section = Section(.08,.06,.003)
    area = .08*.06 - .074*.054
    iweak = (.08*.06**3 - .074*.054**3)/12
    sy, e = 200e6, material.axial_modulus_pa()
    transition_length = math.sqrt(2 * math.pi**2 * e / sy) * math.sqrt(iweak / area)
    def check(length):
        return _column_check(section, material, length, 1., 1000., 1., "johnson-euler", sy)
    low, high = check(transition_length*.999999), check(transition_length*1.000001)
    assert low["model_branch"] == "johnson" and high["model_branch"] == "euler"
    for row in (low, high):
        assert row["model_capacity_n"] == pytest.approx(area*sy/2, rel=3e-6)
    stub = check(.001)
    assert stub["model_capacity_n"] == pytest.approx(area*sy, rel=1e-6)


def test_johnson_short_column_with_optional_compressive_yield_and_no_tension_ratio():
    args = KW | dict(waypoints={"up": [0,.9,0,0,0,0]}, buckling_k_factors=(2.,2.))
    default = select_walls([.003], [.003], **args)["candidates"][0]
    assert default["columns"]["upper_arm"]["model_capacity_n"] is None
    johnson = select_walls([.003], [.003], **args, buckling_model="johnson-euler",
                           column_compressive_yield_pa=180e6)["candidates"][0]
    upper = johnson["columns"]["upper_arm"]
    assert upper["model_branch"] == "johnson" and upper["qualifies"] and upper["elastic_load_factor"] is None
    assert upper["model_load_factor"] == pytest.approx(upper["model_capacity_n"]/upper["compression_n"])
    tension = select_walls([.003], [.003], **(args | dict(waypoints={"down":[0,-.9,0,0,0,0]})),
                           buckling_model="johnson-euler")["candidates"][0]["columns"]["upper_arm"]
    assert tension["status"] == "no_compression" and tension["model_load_factor"] is None


@pytest.mark.parametrize("opts", [dict(buckling_model="johnson-euler"), dict(buckling_model="invalid"),
                                   dict(buckling_k_factors=(1.,1.), column_compressive_yield_pa=0.)])
def test_invalid_column_model_inputs(opts):
    with pytest.raises(ValueError):
        select_walls([.003], [.003], **KW, **opts)


def test_plate_buckling_closed_form_for_four_faces_and_signed_gradients():
    from math import pi
    from core.materials import get_material
    from projects.manipulator.wall_sizing import _plate_checks
    from projects.manipulator.arm import Section
    m = get_material("alsi10mg_slm")
    # At y = ±0.04, z = ±0.03 m, normal = -5 + 500*y - 250*z MPa.
    face = _plate_checks(Section(.081,.061,.001), dict(axial_stress_pa=-5e6,
                         normal_gradient_y_pa_m=500e6, normal_gradient_z_pa_m=-250e6), m, 4., 180e6)
    assert face["+y"]["status"] == "no_compression"
    assert face["-y"]["compression_pa"] == pytest.approx(32.5e6)
    assert face["+z"]["compression_pa"] == pytest.approx(32.5e6)
    assert face["-z"]["compression_pa"] == pytest.approx(17.5e6)
    expected = 4*pi*pi*m.axial_modulus_pa()/(12*(1-m.poisson_ratio**2))*(.001/.08)**2
    assert face["+z"]["ideal_critical_pa"] == pytest.approx(expected)
    assert face["+z"]["qualifies"]
    fail = _plate_checks(Section(.081,.061,.001), dict(axial_stress_pa=-2*expected,
                         normal_gradient_y_pa_m=0., normal_gradient_z_pa_m=0.), m, 4., 180e6)
    assert fail["+z"]["status"] == "over_critical_stress" and not fail["+z"]["qualifies"]


def test_plate_qualification_tracks_wall_endpoints_and_omits_inelastic_reserve():
    r = select_walls([.001,.003], [.001], 1e8, .1, [100.]*6, plate_buckling_k=4.,
                     plate_proportional_limit_pa=180e6, wall_undersize_m=(.0001,.0001))
    thin, stock = r["candidates"]
    assert thin["plate_qualifies"] and r["selected"]["upper_wall_m"] == .001
    assert stock["root_plates"]["upper_arm:-y"]["status"] == "outside_elastic_range"
    assert not stock["plate_qualifies"]
    side = thin["root_plates"]["upper_arm:+z"]
    reduced = thin["endpoints"]["upper_reduced"]["root_plates"]["upper_arm:+z"]
    assert reduced["ideal_critical_pa"] < side["ideal_critical_pa"]
    assert reduced["compression_pa"] > side["compression_pa"]


@pytest.mark.parametrize("opts", [dict(plate_buckling_k=4.), dict(plate_proportional_limit_pa=180e6),
                                   dict(plate_buckling_k=-1.,plate_proportional_limit_pa=180e6)])
def test_invalid_plate_parameters(opts):
    with pytest.raises(ValueError, match="plate|Plate"):
        select_walls([.003], [.003], **KW, **opts)


def test_tradeoffs_preserve_distinct_governing_geometry_and_mass_tradeoff():
    report = select_walls([.003, .004], [.003], wall_undersize_m=(.0002, .0002), **KW)
    thin, chosen = report["tradeoffs"]
    failures = {r["check"]: r for r in thin["findings"]}
    assert failures.keys() == {"stress", "displacement"}
    assert failures["stress"]["witness"]["endpoint"] == "upper_reduced"
    displacement = failures["displacement"]
    assert set(displacement["endpoints"]) == {"upper_reduced", "both_reduced", "forearm_reduced"}
    assert displacement["witness"]["endpoint"] == "both_reduced"
    assert displacement["witness"]["excess"] == pytest.approx(2.37397e-6, rel=1e-5)
    assert thin["mass_delta_vs_selected_kg"] == pytest.approx(-.129884, rel=1e-5)
    assert chosen["selected"] and chosen["findings"] == []


def test_tradeoffs_distinguish_model_applicability_from_torque_overload():
    opts = KW | dict(limits_nm=[.1]*6, waypoints={"up": [0,.9,0,0,0,0]},
                     buckling_k_factors=(2.,2.), plate_buckling_k=4., plate_proportional_limit_pa=1e6)
    report = select_walls([.003], [.003], **opts)
    summary, = report["tradeoffs"]
    assert summary["mass_delta_vs_selected_kg"] is None and not summary["selected"]
    findings = summary["findings"]
    assert {f["check"] for f in findings if f["kind"] == "unassessed"} == {
        "column_min_slenderness", "plate_elastic_range"}
    torque = next(f for f in findings if f["check"] == "torque")
    assert torque["kind"] == "over_limit" and torque["endpoints"] == ["nominal"]
    assert torque["witness"]["pose"] == "up"
    assert torque["witness"]["demand"] > torque["witness"]["limit"] == .1


def test_static_segment_keeps_manufacturing_endpoints_and_named_waypoints():
    from projects.manipulator.arm import joint_segment_samples
    from projects.manipulator.wall_sizing import select_for_export
    start, end = [0,-1,0,0,0,0], [0,1,0,0,0,0]
    angles = joint_segment_samples(start, end, 3)
    opts = KW | dict(upper_walls_m=[.004], forearm_walls_m=[.003], waypoints={"start": start, "other": [0,.2,0,0,0,0]},
                     wall_undersize_m=(.0001,.0001), stress_limit_pa=1e8, tool_limit_m=.1)
    report = select_for_export(opts, end, False, configurations=angles)
    assert len(report["poses_rad"]) == 4 and "other" in report["poses_rad"]
    samples = report["export_pose_qualification"]["sampled_segment"]["samples"]
    assert all(set(s["endpoints"]) == {"nominal","upper_reduced","forearm_reduced","both_reduced"} for s in samples)
    assert samples[1]["endpoints"]["both_reduced"]["peak_tool_displacement_m"] > samples[1]["endpoints"]["nominal"]["peak_tool_displacement_m"]


def test_folded_segment_shoulder_torque_governs_at_reduced_stock():
    from dataclasses import replace

    from core.assembly.kinematics import forward_kinematics
    from core.materials import get_material
    from projects.manipulator.arm import build_arm, joint_segment_samples, starting_sections
    from projects.manipulator.wall_sizing import select_for_export

    start, end = [0,0,2.7,0,0,0], [0,.15,2.7,0,0,0]
    opts = KW | dict(upper_walls_m=[.004], forearm_walls_m=[.003], waypoints={"a": start},
                     wall_undersize_m=(.0002,.0002), stress_limit_pa=1e8, tool_limit_m=.1, limits_nm=[100,9,100,100,100,100])
    report = select_for_export(opts, end, True, configurations=joint_segment_samples(start, end, 3))
    segment = report["export_pose_qualification"]["sampled_segment"]
    torques = segment["governing_joint_torques"]
    shoulder = torques["j2_shoulder"]
    assert len(torques) == 6 and shoulder["endpoint"] == "both_reduced"
    assert shoulder["sample_index"] == 2 and shoulder["joints_rad"] == end
    assert torques["j3_elbow"]["endpoint"] == "nominal"
    assert torques["j1_base_yaw"]["required_nm"] == 0 and torques["j1_base_yaw"]["sample_index"] == 0

    # At zero yaw the shoulder axis is z. A vertical load has moment -weight times x offset.
    sections = starting_sections()
    for name, wall in (("upper_arm", .0038), ("forearm", .0028)):
        sections[name] = replace(sections[name], wall_thickness_m=wall)
    arm = build_arm(sections)
    density = get_material(arm.material_id).density_kg_m3
    fk = forward_kinematics(arm, end)
    shoulder_x = fk.joint_origins["j2_shoulder"][0]
    mass_moment = 0.
    for link in arm.links[1:]:
        xf = fk.link_transforms[link.name]
        center_x = xf[0,3] + xf[0,:3] @ link.com_local()
        mass_moment += link.mass_kg(density) * (center_x - shoulder_x)
    tip_x = fk.tool[0,3]
    tool_x = tip_x + fk.tool[0,:3] @ opts["tool_com_m"]
    mass_moment += opts["target_kg"]*(tip_x-shoulder_x) + opts["tool_mass_kg"]*(tool_x-shoulder_x)
    expected = abs(mass_moment) * 9.80665 * segment["torque_margin"]
    assert segment["torque_unit"] == "N m"
    assert shoulder["gravity_magnitude_nm"] == pytest.approx(abs(mass_moment)*9.80665)
    assert shoulder["required_nm"] == pytest.approx(expected)
    assert shoulder["rating_nm"] == 9 and shoulder["spare_nm"] == pytest.approx(9 - expected)
    capacity = segment["torque_only_payload_interval"]
    assert capacity["upper_witness"]["endpoint"] == "both_reduced"
    assert capacity["upper_witness"]["joint"] == "j2_shoulder"
    slope = abs(tip_x - shoulder_x) * 9.80665 * segment["torque_margin"]
    assert capacity["max_payload_kg"] == pytest.approx(opts["target_kg"] + (9 - expected) / slope)


def test_torque_only_sampled_payload_interval_respects_counterbalance_and_near_zero_slopes():
    from math import pi

    from projects.manipulator.arm import joint_segment_samples
    from projects.manipulator.wall_sizing import select_for_export

    start, end = [0,-.2,0,0,0,0], [0,.2,0,0,0,0]
    poses = joint_segment_samples(start, end, 3)
    opts = KW | dict(upper_walls_m=[.004], forearm_walls_m=[.003], stress_limit_pa=1e8, tool_limit_m=.1,
                     limits_nm=[100,100,100,100,2,100], tool_com_m=(-1,0,0), waypoints={"start":start},
                     wall_undersize_m=(.0001,.0001))
    segment = select_for_export(opts, end, True, configurations=poses)["export_pose_qualification"]["sampled_segment"]
    capacity = segment["torque_only_payload_interval"]
    lo, hi = capacity["min_payload_kg"], capacity["max_payload_kg"]
    assert (lo,hi) == pytest.approx((1.503082483,3.451895121))
    assert capacity["additional_above_target_kg"] == pytest.approx(hi - opts["target_kg"])
    for key in ("lower_witness","upper_witness"):
        assert capacity[key]["joint"] == "j5_wrist_pitch" and capacity[key]["sample_index"] == 1

    # Check both just-inside and just-outside targets on the catalog's normal screening path.
    for mass, allowed in ((lo-.0001,False), (lo+.0001,True), (hi-.0001,True), (hi+.0001,False)):
        checked = select_walls(**(opts | dict(target_kg=mass, waypoints={str(i):q for i,q in enumerate(poses)})))
        assert checked["candidates"][0]["torque_passes"] == allowed

    vertical = [0,pi/2,0,0,0,0]
    opts.update(waypoints={"up":vertical}, tool_mass_kg=0, limits_nm=[100]*6)
    result = select_for_export(opts, vertical, True, configurations=[vertical,vertical])
    cap = result["export_pose_qualification"]["sampled_segment"]["torque_only_payload_interval"]
    assert cap["min_payload_kg"] == 0
    assert cap["max_payload_kg"] is None and cap["upper_witness"] is None


@pytest.mark.parametrize("compliant", [False, True])
def test_combined_mass_bound_matches_direct_elastic_response_on_each_side(compliant):
    from projects.manipulator.arm import joint_segment_samples
    from projects.manipulator.wall_sizing import select_for_export

    start, end = [0,-1,0,0,0,0], [0,1,0,0,0,0]
    opts = KW | dict(upper_walls_m=[.004], forearm_walls_m=[.003], stress_limit_pa=1e9,
                     tool_limit_m=55e-6, limits_nm=[100]*6, wall_undersize_m=(.0001,.0001))
    if compliant:
        start, end = [.2,.3,-.4,.2,.5,-.3], [.4,.8,-1.2,.3,.5,.2]
        opts.update(tool_limit_m=.0004, tool_com_m=(.08,.04,.06), joint_stiffness_nm_rad=[1e5]*6,
                    tube_torsion=True, wall_undersize_m=(0.,0.))
    poses = joint_segment_samples(start,end,3)
    opts["waypoints"] = {"s":start}
    report = select_for_export(opts, end, True, configurations=poses)
    segment = report["export_pose_qualification"]["sampled_segment"]
    bounds = segment["torque_and_displacement_payload_interval"]
    hi = bounds["max_payload_kg"]
    assert bounds["feasible"] and hi == pytest.approx(5.388178608 if compliant else 3.247458427)
    assert bounds["upper_witness"]["constraint"] == "displacement"
    assert bounds["upper_witness"]["endpoint"] == ("nominal" if compliant else "both_reduced")
    assert hi < segment["torque_only_payload_interval"]["max_payload_kg"]
    for offset, allowed in ((-.0001,True), (.0001,False)):
        point = select_walls(**(opts | dict(target_kg=hi+offset, waypoints={str(i):q for i,q in enumerate(poses)})))
        assert point["candidates"][0]["displacement_passes"] == allowed
        assert point["candidates"][0]["torque_passes"]


def test_sampled_root_stress_capacity_replays_the_reported_corner_and_endpoint():
    from projects.manipulator.arm import joint_segment_samples
    from projects.manipulator.wall_sizing import select_for_export
    start, end = [0,-1,0,0,0,0], [0,1,0,0,0,0]
    poses = joint_segment_samples(start, end, 3)
    opts = KW | dict(upper_walls_m=[.004], forearm_walls_m=[.003], limits_nm=[100]*6, stress_limit_pa=1.25e6,
                     tool_limit_m=55e-6, waypoints={"start":start}, wall_undersize_m=(.0001,.0001))
    result = select_for_export(opts, end, True, configurations=poses)
    segment = result["export_pose_qualification"]["sampled_segment"]
    bound = segment["torque_displacement_and_root_stress_payload_interval"]
    hi = bound["max_payload_kg"]
    assert hi == pytest.approx(3.119001123)
    assert hi < segment["torque_and_displacement_payload_interval"]["max_payload_kg"]
    witness = bound["upper_witness"]
    assert (witness["sample_index"], witness["endpoint"], witness["link"], witness["corner"]) == (
        1, "forearm_reduced", "forearm", "-y,-z")
    assert witness["bias_pa"] + hi*witness["slope_pa_per_kg"] == pytest.approx(-opts["stress_limit_pa"])
    for mass, expected in ((hi-.0001,True), (hi+.0001,False)):
        direct = select_walls(**(opts | dict(target_kg=mass, waypoints={str(i):q for i,q in enumerate(poses)})))
        row, = direct["candidates"]
        assert row["stress_passes"] == expected and row["torque_passes"] and row["displacement_passes"]


def test_directional_root_allowable_changes_payload_ceiling_and_catalog_findings():
    from projects.manipulator.arm import joint_segment_samples
    from projects.manipulator.wall_sizing import select_for_export
    start, end = [0,-1,0,0,0,0], [0,1,0,0,0,0]
    poses = joint_segment_samples(start,end,3)
    opts = KW | dict(upper_walls_m=[.004], forearm_walls_m=[.003], limits_nm=[100]*6, stress_limit_pa=1.25e6,
                     root_compression_limit_pa=1.23e6, principal_tension_limit_pa=9e6,
                     tool_limit_m=55e-6, waypoints={"start":start}, wall_undersize_m=(.0001,.0001))
    r = select_for_export(opts,end,True,configurations=poses)
    q = r["export_pose_qualification"]
    assert q["scope"]["principal_allowables_pa"] == {"tension":9e6}
    assert q["scope"]["root_normal_allowables_pa"] == {"compression":1.23e6}
    cap = q["sampled_segment"]["torque_displacement_and_root_stress_payload_interval"]
    hi, witness = cap["max_payload_kg"], cap["upper_witness"]
    assert hi == pytest.approx(3.053921766) and witness["stress_side"] == "compression"
    assert witness["signed_stress_pa"] == pytest.approx(-1.23e6) and witness["endpoint"] == "forearm_reduced"
    for offset, allowed in ((-.0001, True), (.0001, False)):
        check = select_walls(**(opts | dict(target_kg=hi+offset, waypoints={str(i):q for i,q in enumerate(poses)})))
        row, = check["candidates"]
        assert row["root_normal_compression"]["passes"] == allowed and row["stress_passes"] and row["principal_tension"]["passes"]
        assert row["passes"] == allowed
        if not allowed:
            assert [f["check"] for f in check["tradeoffs"][0]["findings"]] == ["root_normal_compression"]


@pytest.mark.parametrize("invalid", [{"root_tension_limit_pa": -1}, {"root_compression_limit_pa": float("nan")}])
def test_invalid_signed_root_allowables(invalid):
    with pytest.raises(ValueError, match="Root normal"):
        select_walls([.003], [.003], **KW, **invalid)


def test_required_reserve_ranks_candidates_that_pass_both_payloads():
    opts = KW | dict(upper_walls_m=[.004,.003], forearm_walls_m=[.004,.003], limits_nm=[100]*6)
    baseline = select_walls(**opts)
    assert baseline == select_walls(**opts, required_reserve_kg=0)
    assert baseline["selected"]["upper_wall_m"] == baseline["selected"]["forearm_wall_m"] == .003
    report = select_walls(**opts, required_reserve_kg=.2)
    assert report["reserve_case_payload_kg"] == 3.2
    ranked = report["qualified_by_mass"]
    assert [(r["upper_wall_m"], r["forearm_wall_m"]) for r in ranked] == [(.004,.003),(.004,.004)]
    assert [r["arm_link_mass_kg"] for r in ranked] == sorted(r["arm_link_mass_kg"] for r in ranked)
    thin = report["tradeoffs"][0]
    assert thin["target_payload_passes"] and not thin["reserve_passes"] and not thin["passes"]
    assert {(f["load_case"],f["payload_kg"],f["check"]) for f in thin["findings"]} == {
        ("reserve",3.2,"stress"),("reserve",3.2,"displacement")}


def test_reserve_replays_all_endpoint_and_optional_principal_stress_checks():
    opts = KW | dict(upper_walls_m=[.003], forearm_walls_m=[.003], limits_nm=[100]*6,
                     wall_undersize_m=(.0001,.0001), stress_limit_pa=1e8, tool_limit_m=.1,
                     principal_tension_limit_pa=1.4e6)
    report = select_walls(**opts, required_reserve_kg=.5)
    direct = select_walls(**(opts | dict(target_kg=3.5)))
    candidate, = report["candidates"]
    assert candidate["target_payload_passes"] and not candidate["passes"]
    assert candidate["reserve_case"] == direct["candidates"][0]
    assert len(candidate["reserve_case"]["endpoints"]) == 4
    assert report["selected"] is None and report["qualified_by_mass"] == []
    finding, = report["tradeoffs"][0]["findings"]
    assert finding["check"] == "principal_tension" and finding["load_case"] == "reserve"


@pytest.mark.parametrize("reserve", [-.5, float("nan"), float("inf")])
def test_invalid_required_reserve(reserve):
    with pytest.raises(ValueError, match="reserve"):
        select_walls([.003], [.003], **KW, required_reserve_kg=reserve)


def test_counterbalanced_reserve_case_cannot_rescue_a_failing_target():
    opts = KW | dict(upper_walls_m=[.004], forearm_walls_m=[.003], limits_nm=[100,100,100,100,2,100],
                     stress_limit_pa=1e8, tool_limit_m=.1, target_kg=1.4, tool_com_m=(-1,0,0),
                     waypoints={"horizontal":[0]*6}, required_reserve_kg=.6)
    report = select_walls(**opts)
    summary, = report["tradeoffs"]
    assert not summary["target_payload_passes"] and summary["reserve_passes"]
    assert report["selected"] is None
    assert {(f["load_case"],f["check"]) for f in summary["findings"]} == {("target","torque")}


def test_link_mass_budget_shortfall_only_uses_load_qualified_designs():
    opts = KW | dict(upper_walls_m=[.003,.004], forearm_walls_m=[.003,.004], limits_nm=[100]*6, required_reserve_kg=.2)
    free = select_walls(**opts)
    assert select_walls(**opts, link_mass_budget_kg=None) == free
    eligible = free["selected"]["arm_link_mass_kg"]
    tight = select_walls(**opts, link_mass_budget_kg=1.90)
    assert tight["selected"] is None and tight["qualified_by_mass"] == []
    budget = tight["link_mass_budget"]
    assert budget["load_qualified_count"] == 2 and budget["minimum_shortfall_kg"] == pytest.approx(eligible - 1.90)
    assert budget["lightest_load_qualified"] == free["qualified_by_mass"][0]
    thin = tight["tradeoffs"][0]
    assert thin["mass_budget_spare_kg"] > 0 and not thin["load_cases_pass"]
    stock = next(t for t in tight["tradeoffs"] if (t["upper_wall_m"],t["forearm_wall_m"]) == (.004,.003))
    assert stock["load_cases_pass"] and [f["check"] for f in stock["findings"]] == ["link_mass_budget"]
    exact = select_walls(**opts, link_mass_budget_kg=eligible)
    assert exact["selected"]["mass_budget_spare_kg"] == exact["link_mass_budget"]["minimum_shortfall_kg"] == 0
    assert len(exact["qualified_by_mass"]) == 1


def test_mass_budget_shortfall_undefined_if_no_structural_candidate_passes():
    opts = KW | dict(upper_walls_m=[.003], forearm_walls_m=[.003], stress_limit_pa=1, link_mass_budget_kg=0.)
    report = select_walls(**opts)
    assert report["link_mass_budget"] == dict(limit_kg=0., load_qualified_count=0,
                                             minimum_shortfall_kg=None, lightest_load_qualified=None)
    assert report["selected"] is None


@pytest.mark.parametrize("value", [-1.,float("inf"),float("nan")])
def test_invalid_link_mass_budget(value):
    with pytest.raises(ValueError, match="mass budget"):
        select_walls([.003], [.003], **KW, link_mass_budget_kg=value)


def test_mass_displacement_frontier_handles_dominance_and_exact_ties():
    from projects.manipulator.wall_sizing import _mass_displacement_frontier
    # (mass, displacement). Equal objectives preserve both geometries.
    pairs = [(3,5), (1,6), (2,6), (1,5), (1,5), (3,4), (4,4), (2,7)]
    rows = [dict(arm_link_mass_kg=m, upper_wall_m=i, forearm_wall_m=1., passes=True,
                 peak_tool_displacement_m=d, displacement_pose="p") for i,(m,d) in enumerate(pairs)]
    frontier = _mass_displacement_frontier(rows, 3., 0.)
    assert [p["upper_wall_m"] for p in frontier] == [3,4,5]
    assert all(p["within_mass_budget"] is None for p in frontier)
    # Cancellation can make the target deflect more than the reserve.
    sample = rows[0] | dict(reserve_case=rows[5])
    assert _mass_displacement_frontier([sample], 3.,.2)[0]["witness"]["load_case"] == "target"
    assert _mass_displacement_frontier([sample | {"passes":False}], 3.,.2) == []


def test_load_qualified_frontier_includes_overbudget_improvement_and_measured_witness():
    opts = KW | dict(upper_walls_m=[.003,.004], forearm_walls_m=[.003,.004], limits_nm=[100]*6,
                     wall_undersize_m=(.0001,.0001), required_reserve_kg=.2, link_mass_budget_kg=2.)
    report = select_walls(**opts)
    frontier = report["mass_displacement_frontier"]
    assert [(p["upper_wall_m"],p["forearm_wall_m"]) for p in frontier] == [(.004,.003),(.004,.004)]
    assert [p["within_mass_budget"] for p in frontier] == [True,False]
    assert [p["worst_displacement_m"] for p in frontier] == pytest.approx([54.383155925e-6,49.721057224e-6])
    for p in frontier:
        assert p["witness"] == dict(load_case="reserve", payload_kg=3.2, endpoint="both_reduced", pose="extended")
    assert [(r["upper_wall_m"],r["forearm_wall_m"]) for r in report["qualified_by_mass"]] == [(.004,.003)]


def test_select_minimum_displacement_respects_budget_and_deterministic_ties():
    from projects.manipulator.wall_sizing import _mass_displacement_frontier, _select_candidate
    # Exact equal scores and masses, plus a stiffer over-budget geometry.
    rows = [dict(upper_wall_m=u, forearm_wall_m=f, arm_link_mass_kg=m, peak_tool_displacement_m=d,
                 displacement_pose="p", load_cases_pass=True, passes=m<=3, mass_budget_spare_kg=3-m)
            for u,f,m,d in [(3,2,3,4), (2,4,3,4), (2,3,3,4), (1,3,2,5), (4,4,4,2)]]
    frontier = _mass_displacement_frontier(rows, 1, 0)
    assert _select_candidate(rows, frontier, "min-worst-displacement") is rows[2]
    assert _select_candidate(rows[::-1], frontier[::-1], "min-worst-displacement") is rows[2]
    assert _select_candidate(rows, frontier, "min-mass") is rows[3]
    assert _select_candidate([], [], "min-worst-displacement") is None
    with pytest.raises(ValueError, match="objective"):
        select_walls([.003], [.003], **KW, selection_objective="unknown")


def test_offset_payload_load_equivalence_and_capacity_replay():
    from projects.manipulator.arm import joint_segment_samples
    from projects.manipulator.wall_sizing import select_for_export
    p, q = [.2,.3,-.4,.2,.5,-.3], [.4,.8,-1.2,.3,.5,.2]
    poses = joint_segment_samples(p,q,3)
    payload_com, tool_com = (.04,.01,.02), (.08,.04,.06)
    opts = KW | dict(upper_walls_m=[.004],forearm_walls_m=[.003], stress_limit_pa=1e9,tool_limit_m=.0004,
                     limits_nm=[100]*6, tool_com_m=tool_com, payload_com_m=payload_com,
                     waypoints={str(i):v for i,v in enumerate(poses)}, joint_stiffness_nm_rad=[1e5]*6, tube_torsion=True)
    r = select_for_export(opts, q, True, configurations=poses)
    record = r["selected"]
    # Equal first moments give equal joint, torsional and bending responses at fixed payload.
    center = [(3*a+.5*b)/3.5 for a,b in zip(payload_com,tool_com)]
    equivalent = select_walls(**(opts | dict(target_kg=0., tool_mass_kg=3.5, tool_com_m=center)))["selected"]
    assert record["peak_root_stress_pa"] == pytest.approx(equivalent["peak_root_stress_pa"])
    assert record["peak_tool_displacement_m"] == pytest.approx(equivalent["peak_tool_displacement_m"])
    assert record["tube_torsion_by_pose"]["1"]["upper_arm"]["axial_torque_nm"] == pytest.approx(
        equivalent["tube_torsion_by_pose"]["1"]["upper_arm"]["axial_torque_nm"])
    qualification = r["export_pose_qualification"]
    assert qualification["scope"]["payload_com_m"] == list(payload_com)
    cap = qualification["sampled_segment"]["torque_displacement_and_root_stress_payload_interval"]
    hi = cap["max_payload_kg"]
    for delta, allowed in ((-.0001,True),(.0001,False)):
        row, = select_walls(**(opts | dict(target_kg=hi+delta)))["candidates"]
        assert row["passes"] == allowed


def test_offset_payload_moves_selection_to_a_thicker_upper_arm():
    opts = KW | dict(upper_walls_m=[.003,.004],forearm_walls_m=[.003,.004], limits_nm=[100]*6)
    reference = select_walls(**opts)
    assert reference == select_walls(**opts,payload_com_m=(0,0,0))
    moved = select_walls(**opts,payload_com_m=(.04,0,.02))
    assert reference["selected"]["upper_wall_m"] == .003 and moved["selected"]["upper_wall_m"] == .004
    assert moved["candidates"][0]["peak_tool_displacement_m"] == pytest.approx(62.95883594e-6)


def test_budget_shortfall_replay_matches_governing_displacement_at_reserve():
    opts = dict(upper_walls_m=[.001, .0012], forearm_walls_m=[.001, .0012],
                stress_limit_pa=1e8, tool_limit_m=.0008, limits_nm=[1000]*6,
                waypoints={"upright": [0, math.pi/2, 0, 0, 0, 0], "extended": [0]*6},
                target_kg=20., required_reserve_kg=1., wall_undersize_m=(.0001, .0001),
                plate_min_factor=2., plate_buckling_k=4., plate_proportional_limit_pa=180e6)
    rejected = select_walls(**opts, link_mass_budget_kg=1.38)
    budget = rejected["link_mass_budget"]
    stock = budget["lightest_load_qualified"]
    assert rejected["selected"] is None and budget["load_qualified_count"] == 1
    assert (stock["upper_wall_m"], stock["forearm_wall_m"]) == (.0012, .0012)
    threshold = stock["arm_link_mass_kg"]
    assert threshold - 1.38 == budget["minimum_shortfall_kg"] == pytest.approx(.01874060603)
    headroom = budget["lightest_load_qualified_tool_headroom"]
    assert headroom["headroom_m"] == pytest.approx(.00000960950342)
    assert headroom["witness"] == dict(load_case="reserve", payload_kg=21., endpoint="both_reduced", pose="extended")
    assert select_walls(**opts, link_mass_budget_kg=math.nextafter(threshold, 0.))["selected"] is None
    replay = select_walls(**opts, link_mass_budget_kg=threshold)
    assert replay["selected"]["mass_budget_spare_kg"] == 0.
    assert replay["selected_tool_displacement_headroom"] == headroom


def test_one_wall_nominal_matches_independent_replays_at_selected_stock():
    opts = dict(upper_walls_m=[.0012], forearm_walls_m=[.0012], stress_limit_pa=1e8,
                tool_limit_m=.0008, limits_nm=[1000]*6, target_kg=20., required_reserve_kg=1.,
                waypoints={"extended": [0]*6, "upright": [0,math.pi/2,0,0,0,0]})
    report = select_walls(**opts, wall_undersize_m=(.0001,.0001))
    baseline = report["selected_tool_displacement_headroom"]["demand_m"]
    fixed = report["selected_tool_displacement_with_one_wall_nominal"]
    for link, undersizes, remaining, endpoint in [("upper_arm",(0.,.0001),"forearm","forearm_reduced"),
                                                 ("forearm",(.0001,0.),"upper_arm","upper_reduced")]:
        independent = select_walls(**opts, wall_undersize_m=undersizes)
        expected = independent["selected_tool_displacement_headroom"]
        assert fixed[link] == dict(**expected, reduction_m=baseline-expected["demand_m"])
        root = report["selected_root_normal_stress_with_one_wall_nominal"][link]
        replay = independent["selected_root_normal_stress_headroom"]
        full_stress = report["selected_root_normal_stress_headroom"]["demand_pa"]
        assert root == dict(**replay, reduction_pa=full_stress-replay["demand_pa"])
        # Cross-check the independent replay directly against its raw endpoint stresses.
        points = independent["selected"]["reserve_case"]["endpoints"]
        witness = root["witness"]
        assert root["demand_pa"] == max(p["peak_root_stress_pa"] for p in points.values())
        assert root["headroom_pa"] == opts["stress_limit_pa"] - root["demand_pa"]
        assert witness == dict(load_case="reserve", payload_kg=21., link="upper_arm", pose="extended",
                               endpoint="nominal" if link == "upper_arm" else "upper_reduced")
        assert expected["witness"] == dict(load_case="reserve", payload_kg=21., endpoint=endpoint, pose="extended")
        assert set(independent["selected_tool_displacement_with_one_wall_nominal"]) == {remaining}
    assert fixed["upper_arm"]["reduction_m"] == pytest.approx(.000040437042)
    assert fixed["forearm"]["reduction_m"] == pytest.approx(.0000221934986)
    stress = report["selected_root_normal_stress_with_one_wall_nominal"]
    assert stress["upper_arm"]["reduction_pa"] == pytest.approx(1373482.079)
    assert stress["forearm"]["reduction_pa"] == 0.


def test_selected_stress_displacement_utilization_switches_and_exact_ties():
    opts = dict(upper_walls_m=[.0012], forearm_walls_m=[.0012], limits_nm=[1000]*6,
                target_kg=20., required_reserve_kg=1., wall_undersize_m=(.0001,.0001),
                waypoints={"extended": [0]*6, "upright": [0,math.pi/2,0,0,0,0]})
    base = select_walls(**opts, stress_limit_pa=100e6, tool_limit_m=.0008)
    stress = base["selected_root_normal_stress_headroom"]["demand_pa"]
    displacement = base["selected_tool_displacement_headroom"]["demand_m"]
    for smax, dmax, expected in [(100e6,.0008,["tool_displacement"]),
                                 (17.4e6,.0008,["root_normal_stress"]),
                                 (stress,displacement,["root_normal_stress","tool_displacement"])]:
        report = select_walls(**opts, stress_limit_pa=smax, tool_limit_m=dmax)
        c = report["selected_stress_displacement_comparison"]
        assert c["governing_checks"] == expected
        assert c["utilization"] == dict(root_normal_stress=stress/smax, tool_displacement=displacement/dmax)
        assert c["witnesses"]["root_normal_stress"]["endpoint"] == "upper_reduced"
        assert c["witnesses"]["tool_displacement"]["endpoint"] == "both_reduced"


def test_eligible_stress_displacement_ranking_preserves_budget_and_mass_selection():
    opts = dict(upper_walls_m=[.001,.0012], forearm_walls_m=[.001,.0012], stress_limit_pa=21e6,
                tool_limit_m=.001, limits_nm=[1000]*6, waypoints={"extended":[0]*6}, target_kg=20.,
                required_reserve_kg=1., wall_undersize_m=(.0001,.0001))
    for budget, best_gauges in [(None,(.0012,.0012)), (1.38,(.0012,.001))]:
        r = select_walls(**opts, link_mass_budget_kg=budget)
        ranking = r["qualified_by_stress_displacement_margin"]
        assert len(ranking) == (4 if budget is None else 3)
        assert (ranking[0]["upper_wall_m"],ranking[0]["forearm_wall_m"]) == best_gauges
        assert (r["selected"]["upper_wall_m"],r["selected"]["forearm_wall_m"]) == (.001,.001)
        assert ranking[0]["minimum_fractional_headroom"] == pytest.approx(.177395843 if budget is None else .085655013)
        assert all(row["peak_utilization"] == max(row["utilization"].values()) for row in ranking)
    assert select_walls(**opts, link_mass_budget_kg=1.)["qualified_by_stress_displacement_margin"] == []


def test_stress_displacement_rank_ties_by_mass_then_gauges():
    from projects.manipulator.wall_sizing import _rank_stress_displacement
    point = dict(passes=True,peak_root_stress_pa=2.,stress_link="forearm",stress_pose="horizontal",
                 peak_tool_displacement_m=.5,displacement_pose="vertical")
    gauges = [(2.,2.,4.),(1.,3.,4.),(3.,2.,3.)]
    rows = [dict(point, upper_wall_m=a,forearm_wall_m=b,arm_link_mass_kg=m) for a,b,m in gauges]
    ranked = _rank_stress_displacement(rows,3.,0.,4.,1.)
    assert [r["upper_wall_m"] for r in ranked] == [3.,1.,2.]
    assert all(r["governing_checks"] == ["root_normal_stress","tool_displacement"] for r in ranked)


def test_required_common_headroom_selects_minimum_mass_and_replays_exact_threshold():
    opts = dict(upper_walls_m=[.001,.0012],forearm_walls_m=[.001,.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[1000]*6,waypoints={"extended":[0]*6},target_kg=20.,
                required_reserve_kg=1.,wall_undersize_m=(.0001,.0001))
    baseline = select_walls(**opts)
    assert baseline == select_walls(**opts,min_stress_displacement_headroom=0.)
    ranking = baseline["qualified_by_stress_displacement_margin"]
    threshold = ranking[1]["minimum_fractional_headroom"]
    for margin, gauges in [(threshold,(.0012,.001)), (math.nextafter(threshold,1.),(.0012,.0012))]:
        r = select_walls(**opts,min_stress_displacement_headroom=margin)
        assert (r["selected"]["upper_wall_m"], r["selected"]["forearm_wall_m"]) == gauges
        assert all(p["minimum_fractional_headroom"] >= margin for p in r["qualified_by_stress_displacement_margin"])
        assert r["selected"]["arm_link_mass_kg"] == min(p["arm_link_mass_kg"] for p in ranking
                                                         if p["minimum_fractional_headroom"] >= margin)
    empty = select_walls(**opts,min_stress_displacement_headroom=1.)
    assert empty["selected"] is None and empty["qualified_by_stress_displacement_margin"] == []
    assert any(f["check"] == "stress_headroom" and f["load_case"] == "reserve"
               for f in empty["tradeoffs"][0]["findings"])


@pytest.mark.parametrize("margin",[-.1,1.1,float("nan"),float("inf"),True])
def test_common_headroom_requires_fraction(margin):
    with pytest.raises(ValueError,match="finite fraction"):
        select_walls([.001],[.001],1e8,.001,[1000]*6,min_stress_displacement_headroom=margin)


def test_full_headroom_excludes_a_small_nonzero_utilization():
    r = select_walls([.0012],[.0012],1e100,1e100,[1000]*6, waypoints={"extended":[0]*6},
                     min_stress_displacement_headroom=1.)
    assert r["selected"] is None
    assert not r["candidates"][0]["passes"]


def test_closest_headroom_miss_replays_reduced_floor_and_excludes_other_rejections():
    opts = dict(upper_walls_m=[.001,.0012],forearm_walls_m=[.001,.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[1000]*6,waypoints={"extended":[0]*6},target_kg=20.,
                required_reserve_kg=1.,wall_undersize_m=(.0001,.0001))
    for budget, expected, gap in [(None,(.0012,.0012),.002604157), (1.38,(.0012,.001),.094344987)]:
        r = select_walls(**opts,link_mass_budget_kg=budget,min_stress_displacement_headroom=.18)
        point = r["closest_common_headroom_only_miss"]
        assert r["selected"] is None and (point["upper_wall_m"],point["forearm_wall_m"]) == expected
        assert point["shortfall_fraction"] == pytest.approx(gap)
        assert point["required_fractional_headroom"] == .18
        witness = point["witnesses"][point["governing_checks"][0]]
        assert witness["load_case"] == "reserve" and witness["payload_kg"] == 21.
        replay = select_walls(**opts,link_mass_budget_kg=budget,min_stress_displacement_headroom=point["minimum_fractional_headroom"])
        assert (replay["selected"]["upper_wall_m"],replay["selected"]["forearm_wall_m"]) == expected
    for changes in ({"link_mass_budget_kg":1.},{"stress_limit_pa":1e6},{"limits_nm":[1.]*6}):
        r = select_walls(**(opts|changes),min_stress_displacement_headroom=.18)
        assert r["closest_common_headroom_only_miss"] is None


def test_keep_mass_or_keep_common_headroom_are_independent_replayable_options():
    opts = dict(upper_walls_m=[.001,.0012],forearm_walls_m=[.001,.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[1000]*6,waypoints={"extended":[0]*6},target_kg=20.,
                required_reserve_kg=1.,wall_undersize_m=(.0001,.0001))
    r = select_walls(**opts,link_mass_budget_kg=1.38,min_stress_displacement_headroom=.1)
    assert r["selected"] is None
    budget = r["link_mass_budget"]
    keep_margin = budget["lightest_load_qualified"]
    keep_budget = r["closest_common_headroom_only_miss"]
    assert budget["minimum_shortfall_kg"] == pytest.approx(.018740606030769)
    assert keep_budget["shortfall_fraction"] == pytest.approx(.01434498698)
    for mass, fraction, expected in [(keep_margin["arm_link_mass_kg"], .1, keep_margin),
                                     (1.38, keep_budget["minimum_fractional_headroom"], keep_budget)]:
        design = select_walls(**opts,link_mass_budget_kg=mass,min_stress_displacement_headroom=fraction)["selected"]
        assert (design["upper_wall_m"],design["forearm_wall_m"]) == (expected["upper_wall_m"],expected["forearm_wall_m"])
    below = math.nextafter(keep_margin["arm_link_mass_kg"], 0.)
    assert select_walls(**opts,link_mass_budget_kg=below,min_stress_displacement_headroom=.1)["selected"] is None
    impossible = select_walls(**opts,link_mass_budget_kg=1.38,min_stress_displacement_headroom=.18)
    assert impossible["link_mass_budget"]["minimum_shortfall_kg"] is None


def test_mass_headroom_frontier_reveals_midpoint_while_enforcing_other_limits():
    opts = dict(upper_walls_m=[.001,.0012],forearm_walls_m=[.001,.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[1000]*6,waypoints={"extended":[0]*6},target_kg=20.,
                required_reserve_kg=1.,wall_undersize_m=(.0001,.0001))
    r = select_walls(**opts,link_mass_budget_kg=1.38,min_stress_displacement_headroom=.1)
    front = r["mass_common_headroom_frontier"]
    assert r["selected"] is None
    assert [(p["upper_wall_m"], p["forearm_wall_m"]) for p in front] == [(.001,.001),(.0012,.001),(.0012,.0012)]
    assert [(p["within_mass_budget"],p["meets_required_headroom"]) for p in front] == [(True,False),(True,False),(False,True)]
    assert [p["minimum_fractional_headroom"] for p in front] == pytest.approx([.003366214,.085655013,.177395843])
    assert select_walls(**(opts|{"limits_nm":[1.]*6}))["mass_common_headroom_frontier"] == []


def test_mass_frontier_retains_equal_metrics_and_excludes_equal_cost_at_higher_mass():
    from projects.manipulator.wall_sizing import _mass_frontier
    points = [dict(arm_link_mass_kg=mass, upper_wall_m=i, forearm_wall_m=1, margin=margin)
              for i,(mass,margin) in enumerate([(1.,.2),(1.,.1),(2.,.2),(2.,.3),(1.,.2)])]
    got = _mass_frontier(points, lambda p: -p["margin"])
    assert [p["upper_wall_m"] for p in got] == [0,4,3]


def test_frontier_upgrade_cost_groups_ties_and_drops_same_mass_inferior_stock():
    from projects.manipulator.wall_sizing import _frontier_upgrades, _mass_frontier
    points = [dict(arm_link_mass_kg=mass, minimum_fractional_headroom=h, upper_wall_m=g,forearm_wall_m=1)
              for g,(mass,h) in enumerate([(1.,.25),(1.,.25),(1.,.1),(2.,.5),(2.,.5),(4.,.75)])]
    frontier = _mass_frontier(points, lambda p:-p["minimum_fractional_headroom"])
    first, second = _frontier_upgrades(frontier)
    assert [p["upper_wall_m"] for p in first["current"]["gauges"]] == [0,1]
    assert [p["upper_wall_m"] for p in first["following"]["gauges"]] == [3,4]
    assert second["current"] == first["following"]
    assert first["gain_percentage_points"] == second["gain_percentage_points"] == 25.
    assert (first["additional_mass_kg"],second["additional_mass_kg"]) == (1.,2.)
    assert _frontier_upgrades([]) == _frontier_upgrades(frontier[:2]) == []


def test_frontier_upgrade_cost_in_twenty_kg_catalog():
    r = select_walls([.001,.0012],[.001,.0012],21e6,.001,[1000]*6,waypoints={"extended":[0]*6},
                     target_kg=20.,required_reserve_kg=1.,wall_undersize_m=(.0001,.0001),
                     link_mass_budget_kg=1.38,min_stress_displacement_headroom=.1)
    first, second = r["mass_common_headroom_upgrades"]
    assert first["additional_mass_kg"] == pytest.approx(.02795598443)
    assert second["additional_mass_kg"] == pytest.approx(.02042801391)
    assert [p["gain_percentage_points"] for p in (first,second)] == pytest.approx([8.228879888,9.174082998])


def test_frontier_torque_increments_match_reserve_pose_replay_and_upstream_mass():
    opts = dict(upper_walls_m=[.001,.0012],forearm_walls_m=[.001,.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[1000]*6,waypoints={"extended":[0]*6,"upright":[0,math.pi/2,0,0,0,0]},
                target_kg=20.,required_reserve_kg=1.,wall_undersize_m=(.0001,.0001))
    r = select_walls(**opts, compare_frontier_torques=True)
    first, middle, last = [p["holding_torques_by_joint"] for p in r["mass_common_headroom_frontier"]]
    assert first["j2_shoulder"]["delta_vs_lightest_nm"] == 0.
    assert middle["j3_elbow"]["delta_vs_lightest_nm"] == 0.  # Upper tube is upstream of elbow.
    assert middle["j2_shoulder"]["delta_vs_lightest_nm"] == pytest.approx(.034399543)
    for joint, delta in [("j2_shoulder",.106217985),("j3_elbow",.021545533)]:
        assert last[joint]["delta_vs_lightest_nm"] == pytest.approx(delta)
        assert last[joint]["witness"] == dict(load_case="reserve",payload_kg=21.,endpoint="nominal",pose="extended")
    # Replay the governing geometry, pose and mass using the existing signed holding model.
    replay = select_walls(**(opts | dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],target_kg=21.,
                            required_reserve_kg=0.,wall_undersize_m=(0.,0.),waypoints={"extended":[0]*6})),
                          report_holding_torques=True)
    for joint, signed in replay["selected"]["holding_torques_nm"]["extended"].items():
        assert last[joint]["required_nm"] == pytest.approx(abs(signed)*replay["torque_margin"])


def test_frontier_joint_utilization_changes_governing_joint_and_retains_exact_ties():
    ratings = [50,180,121.55,50,60,50]
    opts = dict(upper_walls_m=[.001,.0012],forearm_walls_m=[.001,.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,waypoints={"extended":[0]*6,"upright":[0,math.pi/2,0,0,0,0]},
                target_kg=20.,required_reserve_kg=1.,wall_undersize_m=(.0001,.0001),compare_frontier_torques=True)
    report = select_walls(**opts, limits_nm=ratings)
    light, mid, heavy = report["mass_common_headroom_frontier"]
    for p,j in [(light,"j3_elbow"),(mid,"j2_shoulder"),(heavy,"j2_shoulder")]:
        assert p["governing_holding_joints"] == [j]
        entry = p["holding_torques_by_joint"][j]
        assert p["peak_holding_utilization"] == entry["required_nm"] / report["torque_limits_nm"][j]
        assert entry["witness"] == dict(load_case="reserve",payload_kg=21.,endpoint="nominal",pose="extended")
    # Rerun the two largest loads at exactly twice their independently computed holding demand.
    solo = opts | dict(upper_walls_m=[.001],forearm_walls_m=[.001],target_kg=21.,required_reserve_kg=0.,
                       wall_undersize_m=(0.,0.),waypoints={"extended":[0]*6})
    raw = select_walls(**solo,limits_nm=ratings,report_holding_torques=True)
    signed = raw["selected"]["holding_torques_nm"]["extended"]
    for i, joint in [(1,"j2_shoulder"), (2,"j3_elbow")]:
        assert light["holding_torques_by_joint"][joint]["required_nm"] == pytest.approx(abs(signed[joint])*raw["torque_margin"])
        ratings[i] = 2 * light["holding_torques_by_joint"][joint]["required_nm"]
    ratings[4] = 1000.
    ties = select_walls(**solo,limits_nm=ratings)["mass_common_headroom_frontier"][0]
    assert ties["peak_holding_utilization"] == .5
    assert ties["governing_holding_joints"] == ["j2_shoulder","j3_elbow"]


def test_static_rating_reserve_inverts_factored_demand_including_zero_and_replay():
    from fractions import Fraction
    opts = dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],stress_limit_pa=21e6,tool_limit_m=.001,
                waypoints={"extended":[0]*6},target_kg=20.,required_reserve_kg=1.,wall_undersize_m=(.0001,.0001))
    limits = [50,180,121.55,50,60,50]
    for reserve in [0., .2]:
        r = select_walls(**opts, limits_nm=limits, holding_rating_reserve=reserve)
        peaks = r["mass_common_headroom_frontier"][0]["holding_torques_by_joint"]
        for entry in peaks.values():
            exact = Fraction(entry["required_nm"]) / (1-Fraction(reserve))
            minimum = entry["minimum_rating_for_reserve_nm"]
            assert minimum >= exact and math.nextafter(minimum,-math.inf) < exact
            assert entry["additional_rating_nm"] == max(0., minimum-entry["rating_nm"])
        assert peaks["j1_base_yaw"]["minimum_rating_for_reserve_nm"] == 0.
    upgraded = [max(lim,p["minimum_rating_for_reserve_nm"]) for lim,p in zip(limits,peaks.values(),strict=True)]
    replay = select_walls(**opts, limits_nm=upgraded,holding_rating_reserve=.2)
    assert all(j["additional_rating_nm"] == 0 for j in replay["mass_common_headroom_frontier"][0]["holding_torques_by_joint"].values())


@pytest.mark.parametrize("reserve",[-.1,1.,float("nan"),float("inf"),True])
def test_invalid_holding_rating_reserve(reserve):
    with pytest.raises(ValueError,match="Holding rating reserve"):
        select_walls([.001],[.001],1e8,.001,[1000]*6,holding_rating_reserve=reserve)


def test_common_holding_rating_can_be_governed_by_dominated_eligible_stock():
    opts = dict(upper_walls_m=[.001,.0012],forearm_walls_m=[.001,.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[50,180,121.55,50,60,50],waypoints={"extended":[0]*6},
                target_kg=20.,required_reserve_kg=1.,wall_undersize_m=(.0001,.0001),
                holding_rating_reserve=.2,link_mass_budget_kg=1.38)
    r = select_walls(**opts)
    common = r["common_holding_ratings_all_eligible"]
    assert common["stock_count"] == 3
    gauges = {(p["upper_wall_m"],p["forearm_wall_m"]) for p in r["mass_common_headroom_frontier"]}
    assert (.001,.0012) not in gauges and (.0012,.0012) in gauges
    replay = select_walls(**(opts | dict(upper_walls_m=[.001],forearm_walls_m=[.0012],report_holding_torques=True)))
    signed = replay["selected"]["reserve_case"]["endpoints"]["nominal"]["holding_torques_nm"]["extended"]
    for j in ["j2_shoulder","j3_elbow"]:
        e = common["joints"][j]
        assert (e["nominal_upper_wall_m"],e["nominal_forearm_wall_m"]) == (.001,.0012)
        assert e["witness"] == dict(load_case="reserve",payload_kg=21.,endpoint="nominal",pose="extended")
        assert e["minimum_rating_for_reserve_nm"] == pytest.approx(abs(signed[j])*r["torque_margin"]/.8)
    empty = select_walls(**(opts | {"min_stress_displacement_headroom":.1}))
    assert empty["mass_common_headroom_frontier"] and empty["common_holding_ratings_all_eligible"] == dict(stock_count=0,joints={})


def test_discrete_holding_catalog_inclusive_minimum_and_missing_capacity():
    opts = dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[50,180,121.55,50,60,50],waypoints={"extended":[0]*6},
                target_kg=21.,holding_rating_reserve=.2)
    common = select_walls(**opts)["common_holding_ratings_all_eligible"]["joints"]
    shoulder, elbow = "j2_shoulder","j3_elbow"
    threshold = common[shoulder]["minimum_rating_for_reserve_nm"]
    below = math.nextafter(threshold,0.)
    catalog = [(shoulder,220.),(shoulder,threshold),(shoulder,below),(shoulder,threshold),(elbow,130.),(elbow,135.)]
    report = select_walls(**opts,holding_rating_candidates=catalog)["holding_rating_catalog"]
    assert report[shoulder]["candidate_ratings_nm"] == [below,threshold,220.]
    assert report[shoulder]["selected_rating_nm"] == threshold and report[shoulder]["shortfall_nm"] == 0.
    assert report[elbow]["selected_rating_nm"] is None
    assert report[elbow]["shortfall_nm"] == pytest.approx(common[elbow]["minimum_rating_for_reserve_nm"] - 135.)
    empty = select_walls(**opts,link_mass_budget_kg=0.,holding_rating_candidates=catalog)["holding_rating_catalog"]
    assert empty[elbow]["required_rating_nm"] is None and empty[elbow]["shortfall_nm"] is None


@pytest.mark.parametrize("candidate",[("unknown",5.),("j2_shoulder",-1.),("j2_shoulder",float("nan"))])
def test_discrete_holding_catalog_requires_known_joint_and_finite_positive_rating(candidate):
    with pytest.raises(ValueError, match="rating|ratings"):
        select_walls([.0012],[.0012],1e8,.001,[1000]*6, holding_rating_candidates=[candidate])


def test_shared_rating_intersects_catalogs_and_reports_per_axis_overhead():
    from projects.manipulator.wall_sizing import _shared_holding_rating
    opts = dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],stress_limit_pa=21e6,
                tool_limit_m=.001,limits_nm=[50,180,121.55,50,60,50],waypoints={"extended":[0]*6},
                target_kg=21.,holding_rating_reserve=.2)
    a,b = "j2_shoulder","j3_elbow"
    candidates = [(a,210),(a,220),(b,140),(b,220)]
    r = select_walls(**opts,holding_rating_candidates=candidates,shared_rating_joints=[a,b])
    common = r["shared_holding_rating"]
    assert common["common_candidate_ratings_nm"] == [220.] and common["selected_rating_nm"] == 220.
    assert common["extra_vs_individual_nm"] == {a:10., b:80.}
    catalog = r["holding_rating_catalog"]
    for values, expected, gap in [([140.,210.],210.,0.),([140.],None,None),([140.,200.],None,common["required_rating_nm"]-200.)]:
        modified = {a:catalog[a] | {"candidate_ratings_nm":[200.,210.,220.]},
                    b:catalog[b] | {"candidate_ratings_nm":values}}
        result = _shared_holding_rating([a,b],modified)
        assert result["selected_rating_nm"] == expected and result["shortfall_nm"] == gap
    with pytest.raises(ValueError,match="distinct joints"):
        _shared_holding_rating([a,a],catalog)
    no_stock = select_walls(**opts,link_mass_budget_kg=0.,holding_rating_candidates=candidates,shared_rating_joints=[a,b])
    assert no_stock["shared_holding_rating"]["required_rating_nm"] is None


def test_elastic_gear_play_budget_selects_thicker_stock_and_records_failure():
    opts = dict(upper_walls_m=[.0012,.002,.004], forearm_walls_m=[.0012,.002,.004],
                target_kg=20., waypoints={"extended":[0]*6}, stress_limit_pa=30e6, tool_limit_m=.0008,
                limits_nm=[50,180,150,50,60,50])
    previous = select_walls(**opts)["selected"]
    assert previous["upper_wall_m"] == previous["forearm_wall_m"] == .0012
    report = select_walls(**opts, elastic_play_spans=[("j2_shoulder",.001)], elastic_play_limit_m=.0008)
    stock = report["selected"]
    assert stock["upper_wall_m"] == stock["forearm_wall_m"] == .002
    budget = stock["governing_elastic_backlash"]
    assert budget["bound_m"] == pytest.approx(.00073130405) and stock["stress_passes"]
    findings = report["tradeoffs"][0]["findings"]
    assert [(f["check"], f["kind"]) for f in findings] == [("elastic_backlash","observed_exceedance")]
    assert findings[0]["witness"]["demand"] > .0008

    single = dict(opts, upper_walls_m=[.002], forearm_walls_m=[.002])
    reserve = select_walls(**single, required_reserve_kg=1., wall_undersize_m=[.0001,.0001],
                           elastic_play_spans=[("j2_shoulder",.001)], elastic_play_limit_m=.001)
    witness = reserve["selected"]["governing_elastic_backlash"]
    assert (witness["payload_kg"],witness["endpoint"],witness["pose"]) == (21., "both_reduced","extended")
    assert reserve["selected"]["reserve_case"]["endpoints"]["both_reduced"]["elastic_backlash_budget"]["peak_bound_m"] == witness["bound_m"]


def test_static_payload_capacity_with_play_replays_both_reduced_walls():
    opts = dict(upper_walls_m=[.002],forearm_walls_m=[.002],waypoints={"extended":[0]*6},
                stress_limit_pa=30e6,tool_limit_m=.0008,limits_nm=[300]*6,
                elastic_play_spans=[("j2_shoulder",.001)],elastic_play_limit_m=.0008)
    row = select_walls(**opts,target_kg=20.,wall_undersize_m=[.0001,.0001],
                       elastic_play_capacity=True)["candidates"][0]
    capacity = row["wall_endpoint_elastic_play_payload_interval"]
    hi = capacity["max_payload_kg"]
    assert hi == pytest.approx(22.1630986924) and capacity["min_payload_kg"] == 0
    assert capacity["upper_witness"]["endpoint"] == "both_reduced"
    assert capacity["upper_witness"]["constraint"] == "elastic_backlash"
    actual = dict(opts,upper_walls_m=[.0019],forearm_walls_m=[.0019])
    def displacement(kg):
        return select_walls(**actual,target_kg=kg)["candidates"][0]["elastic_backlash_budget"]["peak_bound_m"]
    assert displacement(hi) == pytest.approx(.0008,abs=1e-15)
    assert displacement(hi-1e-4) < .0008 < displacement(hi+1e-4)
    blocked = select_walls(**(opts | {"elastic_play_limit_m":.0002}),target_kg=0.,elastic_play_capacity=True)
    empty = blocked["candidates"][0]["wall_endpoint_elastic_play_payload_interval"]
    assert not empty["feasible"] and empty["infeasible_witness"]["pose"] == "extended"


def test_service_range_selects_lightest_covering_wall_pair_and_traces_near_miss():
    opts = dict(upper_walls_m=[.002,.003],forearm_walls_m=[.002,.003],waypoints={"extended":[0]*6},
                target_kg=20.,stress_limit_pa=30e6,tool_limit_m=.0008,limits_nm=[300]*6,
                elastic_play_spans=[("j2_shoulder",.001)],elastic_play_limit_m=.0008,
                wall_undersize_m=[.0001,.0001])
    r = select_walls(**opts,service_payload_range_kg=[10.,25.])
    assert (r["selected"]["upper_wall_m"],r["selected"]["forearm_wall_m"]) == (.003,.002)
    frontier = r["service_payload_headroom_frontier"]
    assert [(p["upper_wall_m"],p["forearm_wall_m"]) for p in frontier] == [(.003,.002),(.003,.003)]
    assert [p["extra_payload_kg"] for p in frontier] == pytest.approx([2.92356525,7.53465004])
    assert all(p["upper_witness"]["endpoint"] == "both_reduced" for p in frontier)
    budgeted = select_walls(**opts,service_payload_range_kg=[10.,25.],link_mass_budget_kg=1.8)
    assert budgeted["service_payload_headroom_frontier"] == frontier[:1]
    prior = select_walls(**opts)["selected"]
    assert prior["upper_wall_m"] == prior["forearm_wall_m"] == .002
    failure = r["tradeoffs"][1]["findings"][0]["uncovered"][0]
    assert failure["shortfall_kg"] == pytest.approx(25.-24.978902004573026)
    assert failure["witness"]["endpoint"] == "both_reduced" and failure["witness"]["constraint"] == "elastic_backlash"
    single = dict(opts,upper_walls_m=[.002],forearm_walls_m=[.003])
    hi = failure["certified_boundary_kg"]
    assert select_walls(**single,service_payload_range_kg=[hi,hi])["selected"] is not None
    assert select_walls(**single,service_payload_range_kg=[0.,math.nextafter(hi,math.inf)])["selected"] is None
    with pytest.raises(ValueError,match="Service payload range"):
        select_walls(**opts,service_payload_range_kg=[10.,1.])


def test_service_range_lower_bound_and_unbounded_upper():
    from projects.manipulator.wall_sizing import _service_range_check
    span = dict(feasible=True,min_payload_kg=2.,max_payload_kg=None,lower_witness={"pose":"counterbalanced"})
    assert _service_range_check(span,2.,1e6)["passes"]
    assert _service_range_check(span,1.,1e6)["uncovered"] == [
        dict(side="lower",requested_kg=1.,certified_boundary_kg=2.,shortfall_kg=1.,witness=span["lower_witness"])]


def test_paired_increase_budget_selects_middle_forearm_gauge():
    options = dict(upper_walls_m=[.004], forearm_walls_m=[.002,.003,.004], stress_limit_pa=9e6,
                   tool_limit_m=.00032, target_kg=20., limits_nm=[300]*6)
    assert select_walls(**options)["selected"]["forearm_wall_m"] == .002
    screened = select_walls(**options, paired_increase_limits=(2e6,40e-6))
    combined = select_walls(**options, paired_increase_limits=(2e6,40e-6), min_stress_displacement_headroom=.01)
    assert combined["selected"]["forearm_wall_m"] == .003
    thin, middle, reference = screened["candidates"]
    assert not thin["passes"] and middle["passes"] and reference["passes"]
    assert screened["selected"]["forearm_wall_m"] == .003
    assert {f["check"] for f in screened["tradeoffs"][0]["findings"]} == {"paired_root_stress","paired_tool_bending"}
    stress = middle["paired_increase_checks"]["root_stress"]
    bending = middle["paired_increase_checks"]["tool_bending"]
    assert (stress["link"], stress["corner"], stress["pose"]) == ("forearm","-y,-z","extended")
    assert stress["delta_magnitude_pa"] == pytest.approx(1.292603343e6)
    assert bending["delta_m"] == pytest.approx(22.7597632e-6)
    # At the nominal boundary, either extra payload or wall undersize can disqualify the pair.
    for extra in ({"required_reserve_kg":1.}, {"wall_undersize_m":(0.,.0001)}):
        result = select_walls(**(options | {"forearm_walls_m":[.003]}), **extra,
                              paired_increase_limits=(stress["delta_magnitude_pa"], bending["delta_m"]))
        assert result["selected"] is None
    with pytest.raises(ValueError, match="Paired increase"):
        select_walls(**options, paired_increase_limits=(2e6, float("nan")))


def test_paired_service_window_disqualifies_3mm_only_at_higher_service_load():
    options = dict(upper_walls_m=[.004], forearm_walls_m=[.003,.004], target_kg=20.,
                   stress_limit_pa=20e6, tool_limit_m=.001, limits_nm=[500]*6,
                   paired_increase_limits=(2e6,40e-6), elastic_play_spans=[("j2_shoulder",0.)],
                   elastic_play_limit_m=.001)
    assert select_walls(**options)["selected"]["forearm_wall_m"] == .003
    report = select_walls(**options, service_payload_range_kg=[10.,35.])
    assert report["selected"]["forearm_wall_m"] == .004
    thinner = report["candidates"][0]
    assert all(v["passes"] for v in thinner["paired_increase_checks"].values())
    window = thinner["service_payload_range"]["paired_increase_check"]
    assert window["status"] == "witnessed_exceedance"
    assert window["root_stress_maximum"]["payload_kg"] == 35.
    assert window["root_stress_maximum"]["increase_pa"] == pytest.approx(2248577.520113)
    assert window["bending_upper_bound"]["bound_m"] == pytest.approx(39.799252e-6)


def test_paired_service_bounds_find_interior_stress_and_distinguish_uncertain_bending():
    from projects.manipulator.wall_sizing import _paired_service_bounds

    def design(stress, vector):
        return dict(root_corner_stresses_pa={"pose":{"forearm":{"corner":stress}}},
                    tool_bending={"poses":{"pose":{"total_world_m":vector}}})
    low = dict(baseline=design(-2,[1,0,0]), candidate=design(1,[0,1,0]))
    high = dict(baseline=design(2,[-1,0,0]), candidate=design(1,[0,1,0]))
    points = {"forearm_reduced":(low,high)}
    stress = _paired_service_bounds(points,[2.,6.],[.5,3.])
    assert stress["status"] == "witnessed_exceedance"
    assert stress["root_stress_maximum"]["payload_kg"] == 4.
    assert stress["root_stress_maximum"]["increase_pa"] == 1.
    bending = _paired_service_bounds(points,[2.,6.],[1.1,.5])
    assert bending["status"] == "inconclusive_bending_bound"
    assert bending["bending_observed"]["increase_m"] == 0.
    assert bending["bending_upper_bound"]["bound_m"] == pytest.approx(2**.5)
    singleton = _paired_service_bounds({"nominal":(low, low)}, [2.,2.], [1.1,.5])
    assert singleton["status"] == "within_limits"
    assert singleton["bending_upper_bound"]["bound_m"] == 0.


def test_refined_bending_bounds_separate_depth_exhaustion_from_actual_interior_overload():
    from projects.manipulator.wall_sizing import _bending_interval
    import numpy as np

    base = np.array([[-.5,0,0],[1.5,0,0]])
    alt = np.array([[0,1.,0],[0,1.,0]])
    first, coarse, count = _bending_interval(base, alt, [2.,6.], .8, 1)
    assert first["increase_m"] == .5 and coarse["bound_m"] > .8 and count == 1
    witness, _, count = _bending_interval(base, alt, [2.,6.], .8, 2)
    assert witness == {"payload_kg":3., "increase_m":1.} and count == 2


def test_refined_bending_qualifies_3mm_bent_forearm_with_off_axis_payload():
    opts = dict(upper_walls_m=[.004], forearm_walls_m=[.003], target_kg=20., stress_limit_pa=30e6,
                tool_limit_m=.002, limits_nm=[600]*6, payload_com_m=(.05,.12,0),
                waypoints={"bent":[0,.5,-1,0,.5,0]}, service_payload_range_kg=[10.,35.],
                elastic_play_spans=[("j2_shoulder",0.)], elastic_play_limit_m=.002,
                paired_increase_limits=(5e6,41.93e-6))
    crude = select_walls(**opts)
    assert crude["selected"] is None
    assert crude["candidates"][0]["service_payload_range"]["paired_increase_check"]["status"] == "inconclusive_bending_bound"
    refined = select_walls(**opts, paired_bending_depth=3)["selected"]["service_payload_range"]["paired_increase_check"]
    assert refined["bending_midpoint_evaluations"] == 1
    assert refined["bending_observed"]["increase_m"] <= refined["bending_upper_bound"]["bound_m"] <= 41.93e-6
    assert refined["bending_upper_bound"]["payload_interval_kg"] == [22.5,35.]
    with pytest.raises(ValueError, match="depth"):
        select_walls(**opts, paired_bending_depth=11)
