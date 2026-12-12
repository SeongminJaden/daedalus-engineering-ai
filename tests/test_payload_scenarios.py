"""Common catalog choice across independent payload locations."""
import json
import math
import subprocess
import sys

import pytest

from projects.manipulator.payload_scenarios import compare_scenarios
from projects.manipulator.wall_sizing import select_walls

OPTIONS = dict(upper_walls_m=[.003,.004], forearm_walls_m=[.003,.004], limits_nm=[100]*6,
               stress_limit_pa=1.32e6, tool_limit_m=60e-6, target_kg=3., tool_mass_kg=.5, tool_com_m=(.08,.04,0))
CASES = [("centered", [0,0,0]), ("forward", [.04,0,.02])]


def test_common_design_matches_intersection_and_reports_named_failure():
    result = compare_scenarios(CASES, **OPTIONS)
    common = None
    for _, center in CASES:
        direct = select_walls(**OPTIONS, payload_com_m=center)
        eligible = {(r["upper_wall_m"],r["forearm_wall_m"]) for r in direct["candidates"] if r["passes"]}
        common = eligible if common is None else common & eligible
    assert common == {(.004,.003),(.004,.004)}
    assert common == {(r["upper_wall_m"],r["forearm_wall_m"]) for r in result["candidates"] if not r["failed_scenarios"]}
    assert result["selected"]["arm_link_mass_kg"] == pytest.approx(1.950296982)
    assert result["selected"]["worst_displacement_m"] == pytest.approx(54.22822475e-6)
    assert result["selected"]["displacement_witness"]["scenario"] == "forward"
    restricted = compare_scenarios(CASES, **(OPTIONS | dict(upper_walls_m=[.003],forearm_walls_m=[.003])))
    assert restricted["common_count"] == 0 and restricted["selected"] is None
    failures = restricted["candidates"][0]["failed_scenarios"]
    assert failures.keys() == {"forward"}
    assert {f["check"] for f in failures["forward"]} == {"stress","displacement"}


def test_cli_minimax_includes_reserve_and_actual_geometry():
    args = [sys.executable,"-m","projects.manipulator.payload_scenarios","--upper-walls-m",".004",
            "--forearm-walls-m",".003",".004","--limits-nm",*(["100"]*6),"--stress-limit-pa","1e8",
            "--tool-limit-m",".1","--required-reserve-kg",".2","--wall-undersize-m",".0001",".0001",
            "--selection-objective","min-worst-displacement","--scenario","a","0","0","0",
            "--scenario","b",".04","0",".02"]
    result = json.loads(subprocess.check_output(args))
    selected = result["selected"]
    assert selected["forearm_wall_m"] == .004
    assert selected["displacement_witness"] == dict(scenario="b",payload_com_m=[.04,0,.02],load_case="reserve",
            payload_kg=3.2,endpoint="both_reduced",pose="extended")


@pytest.mark.parametrize("cases", [[],[("a",[0,0,0])]*9,
                                  [("a",[0,0,0]),("a",[0,0,0])], [("a",[0,0])], [("a",[0,0,float("inf")])]])
def test_invalid_scenarios(cases):
    with pytest.raises(ValueError):
        compare_scenarios(cases, **OPTIONS)


def test_common_design_export_records_selected_solids_and_every_load_case(tmp_path):
    import xml.etree.ElementTree as ET
    from geometry.cad_export.kernel import find_kernel
    if find_kernel() is None:
        pytest.skip("optional CAD kernel required")
    path = tmp_path / "arm"
    options = OPTIONS | dict(stress_limit_pa=1e8, tool_limit_m=.1, required_reserve_kg=.2,
                             wall_undersize_m=(.0001,.0001), selection_objective="min-worst-displacement")
    result = compare_scenarios(CASES, export_directory=path, static_drives=[("j2_shoulder",50,.8)], **options)
    manifest = json.loads((path / "manifest.json").read_text())
    selected = result["selected"]
    assert selected["upper_wall_m"] == selected["forearm_wall_m"] == .004
    assert manifest["selection_result"]["witness"] == selected["displacement_witness"]
    assert manifest["selection_objective"] == "min-worst-displacement"
    urdf = ET.parse(path / "arm.urdf")
    for link in ("upper_arm","forearm"):
        part = manifest["parts"][link]
        assert (path / part["file"]).is_file() and part["wall_m"] == .004
        mass = float(urdf.find(f"./link[@name='{link}']/inertial/mass").get("value"))
        assert part["step_readback"]["mass_kg"] == pytest.approx(mass)
    evidence = manifest["payload_scenario_qualification"]
    assert evidence["structural_margins"] == selected["structural_margins"]
    assert evidence["holding_torque_envelope"] == selected["holding_torque_envelope"]
    assert evidence["motor_holding_torque_envelope"] == selected["motor_holding_torque_envelope"]
    assert evidence["scope"]["reserve_case_payload_kg"] == 3.2
    assert evidence["cases"].keys() == {"centered","forward"}
    for name, xyz in CASES:
        item = evidence["cases"][name]
        assert item["payload_com_m"] == xyz
        for group in ("target_endpoints","reserve_endpoints"):
            assert set(item[group]) == {"nominal","upper_reduced","forearm_reduced","both_reduced"}
            assert all(row["passes"] for row in item[group].values())
    with pytest.raises(FileExistsError):
        compare_scenarios(CASES, export_directory=path, **options)


def test_no_common_geometry_preserves_findings_and_withholds_export(tmp_path):
    path = tmp_path / "arm"
    cmd = [sys.executable,"-m","projects.manipulator.payload_scenarios","--upper-walls-m",".003",
           "--forearm-walls-m",".003","--limits-nm",*(["100"]*6),"--stress-limit-pa","1320000",
           "--tool-limit-m",".000060","--target-kg","3","--tool-mass-kg",".5","--tool-com-m",".08",".04","0",
           "--scenario","centered","0","0","0","--scenario","forward",".04","0",".02","--export-selected",str(path)]
    run = subprocess.run(cmd,capture_output=True,text=True)
    assert run.returncode == 2 and "No common qualifying design" in run.stderr and not path.exists()
    result = json.loads(run.stdout)
    assert result["selected"] is None and "forward" in result["candidates"][0]["failed_scenarios"]


def test_stale_scenario_stock_is_rejected_before_publishing(tmp_path):
    from projects.manipulator.wall_export import export_selected
    chosen = dict(upper_wall_m=.004,forearm_wall_m=.003,arm_link_mass_kg=1.950296981538461,passes=True)
    mismatched = chosen | {"upper_wall_m":.003}
    assessment = dict(scope={},cases={"centered":dict(target_endpoints={"nominal":mismatched})})
    with pytest.raises(ValueError, match="differs from selected stock"):
        export_selected(chosen | {"scenario_qualification":assessment}, tmp_path / "stale")
    assert not (tmp_path / "stale").exists()


def test_common_structural_margins_use_separate_measured_witnesses_per_limit():
    opts = OPTIONS | dict(upper_walls_m=[.004],forearm_walls_m=[.003],stress_limit_pa=2e6,tool_limit_m=80e-6,
                          required_reserve_kg=.2,wall_undersize_m=(.0001,.0001),root_compression_limit_pa=2e6,
                          principal_tension_limit_pa=3e6, torsional_shear_limit_pa=1e7)
    margins = compare_scenarios(CASES + [("side",[0,0,.08])], **opts)["selected"]["structural_margins"]
    assert margins["shear"]["witness"]["scenario"] == "side"
    assert margins["shear"]["demand"] == pytest.approx(136958.5723)
    assert set(margins) == {"stress","displacement","principal_tension","root_normal_compression","shear"}
    stress, displacement = margins["stress"], margins["displacement"]
    assert stress["spare"] == pytest.approx(628448.4261)
    assert displacement["spare"] == pytest.approx(21.61164967e-6)
    assert stress["witness"]["endpoint"] == "forearm_reduced"
    assert displacement["witness"]["endpoint"] == "both_reduced"
    assert all(m["spare"] == pytest.approx(m["allowable"]-m["demand"]) for m in margins.values())
    for measurement in (stress, displacement):
        assert measurement["witness"]["load_case"] == "reserve" and measurement["witness"]["scenario"] == "forward"
    # Independently rerun the actual physical geometry and point load named by the witness.
    w = stress["witness"]
    single = select_walls(**(opts | dict(upper_walls_m=[w["upper_wall_m"]], forearm_walls_m=[w["forearm_wall_m"]],
                         wall_undersize_m=(0,0), required_reserve_kg=0, target_kg=w["payload_kg"],
                         payload_com_m=w["payload_com_m"])))
    assert single["selected"]["peak_root_stress_pa"] == pytest.approx(stress["demand"])


def test_margin_ignores_unloaded_column_without_an_applicable_capacity():
    from projects.manipulator.payload_scenarios import _structural_measurements
    point = dict(columns={"upper_arm":{"status":"no_compression"},
                          "forearm":{"status":"passes","compression_n":10,"model_capacity_n":125,"pose":"up","model_branch":"johnson"}},
                 root_plates={"upper_arm:+z":{"status":"no_compression"},
                              "forearm:+z":{"status":"passes","compression_pa":50,"ideal_critical_pa":90,"pose":"up"}})
    cols, plate = _structural_measurements(point, {"buckling_min_factor":2})
    assert cols[:4] == ("column_compression",20,125,"N")
    assert cols[4]["model"] == "johnson" and plate[:4] == ("plate_compression",50,90,"Pa")


def test_common_signed_holding_torque_roll_range_matches_offset_weight_moments():
    scenarios = [("forward",[.04,0,.02]),("side",[0,0,-.08])]
    opts = OPTIONS | dict(upper_walls_m=[.004],forearm_walls_m=[.003],limits_nm=[10,40,30,10,15,10],
                          stress_limit_pa=2e6,tool_limit_m=80e-6,required_reserve_kg=.2,
                          wall_undersize_m=(.0001,.0001))
    result = compare_scenarios(scenarios,**opts)
    envelope = result["selected"]["holding_torque_envelope"]
    assert len(envelope["joints"]) == 6 and envelope["torque_margin"] == 1.3
    roll = envelope["joints"]["j4_wrist_roll"]
    # In the extended pose the roll axis is +x. Off-axis downward weight
    # has positive x moment at +z, so the actuator supplies negative torque.
    assert roll["min_nm"] == pytest.approx(-3.2*9.80665*.02)
    assert roll["max_nm"] == pytest.approx(3.2*9.80665*.08)
    assert roll["min_witness"]["scenario"] == "forward" and roll["max_witness"]["scenario"] == "side"
    assert roll["governing_witness"]["load_case"] == "reserve"
    assert roll["spare_nm"] == pytest.approx(10 - 1.3*3.2*9.80665*.08)
    shoulder = envelope["joints"]["j2_shoulder"]
    assert shoulder["governing_witness"]["scenario"] == "forward" and shoulder["required_nm"] == pytest.approx(34.724955209)
    assert shoulder["rating_nm"] == 40 and shoulder["governing_witness"]["pose"] == "extended"


def test_common_holding_torque_retains_negative_governing_corner_in_folded_configuration():
    pose = [0,.15,2.7,0,0,0]
    opts = OPTIONS | dict(upper_walls_m=[.004],forearm_walls_m=[.003],stress_limit_pa=1e8,tool_limit_m=.1,
                          waypoints={"folded":pose},wall_undersize_m=(.0002,.0002))
    result = compare_scenarios([("center",[0,0,0])], **opts)
    row = result["selected"]["holding_torque_envelope"]["joints"]["j2_shoulder"]
    w = row["governing_witness"]
    assert row["peak_signed_nm"] == row["min_nm"] < 0 and w["endpoint"] == "both_reduced"
    assert w["joints_rad"] == pose and (w["upper_wall_m"],w["forearm_wall_m"]) == pytest.approx((.0038,.0028))
    assert row["required_nm"] == pytest.approx(8.818598352)


def test_motor_static_torque_reverses_witnesses_and_applies_margin_once():
    opts = OPTIONS | dict(upper_walls_m=[.004], forearm_walls_m=[.003], limits_nm=[10,40,30,10,15,10],
                          stress_limit_pa=2e6,tool_limit_m=80e-6,required_reserve_kg=.2,wall_undersize_m=(.0001,.0001))
    cases = [("forward",[.04,0,.02]),("side",[0,0,-.08])]
    result = compare_scenarios(cases, **opts, static_drives=[("j2_shoulder",50,.8),("j4_wrist_roll",-20,.75)])
    motors = result["selected"]["motor_holding_torque_envelope"]["joints"]
    shoulder, wrist = motors["j2_shoulder"], motors["j4_wrist_roll"]
    assert shoulder["required_nm"] == pytest.approx(34.724955209/(50*.8))
    assert (wrist["min_nm"],wrist["max_nm"]) == pytest.approx((-3.2*9.80665*.08/15,3.2*9.80665*.02/15))
    assert wrist["min_witness"]["scenario"] == "side" and wrist["max_witness"]["scenario"] == "forward"
    assert wrist["required_nm"] == pytest.approx(-1.3*wrist["min_nm"])
    assert set(motors) == {"j2_shoulder","j4_wrist_roll"}


@pytest.mark.parametrize("drives", [[("x",50,.8)],[("j2_shoulder",50,.8)]*2,[("j2_shoulder",0,.8)],
    [("j2_shoulder",float("inf"),1)],[("j2_shoulder",2,0)],[("j2_shoulder",2,1.1)],[("j2_shoulder",2,float("nan"))]])
def test_invalid_static_drives(drives):
    with pytest.raises(ValueError,match="drive"):
        compare_scenarios(CASES, **OPTIONS, static_drives=drives)

def test_motor_rating_changes_stock_and_records_failure_witness():
    opts = OPTIONS | dict(stress_limit_pa=2e6, tool_limit_m=80e-6, required_reserve_kg=.2,
                          wall_undersize_m=(.0001,.0001), selection_objective="min-worst-displacement",
                          static_drives=[("j2_shoulder",50,.8), ("j4_wrist_roll",-20,.75)])
    cases = [("forward",[.04,0,.02]), ("side",[0,0,-.08])]
    unrestricted = compare_scenarios(cases, **opts)
    assert unrestricted["common_count"] == 4 and unrestricted["selected"]["forearm_wall_m"] == .004
    result = compare_scenarios(cases, **opts, motor_standstill_ratings=[("j2_shoulder", .87)])
    pick = result["selected"]
    assert result["common_count"] == 2 and (pick["upper_wall_m"],pick["forearm_wall_m"]) == (.004,.003)
    motors = pick["motor_holding_torque_envelope"]["joints"]
    assert motors["j2_shoulder"]["passes"] and motors["j2_shoulder"]["spare_nm"] == pytest.approx(.87-.8681238802)
    assert "passes" not in motors["j4_wrist_roll"]
    rejected = next(c for c in result["candidates"] if c["upper_wall_m"] == c["forearm_wall_m"] == .004)
    failure, = rejected["failed_scenarios"]["forward"]
    assert failure["check"] == "motor_continuous_standstill" and failure["required_nm"] == pytest.approx(.8763556653)
    w = failure["witness"]
    assert (w["scenario"], w["load_case"], w["pose"], w["endpoint"]) == ("forward","reserve","extended","nominal")


def test_motor_rating_exact_boundary_and_no_export_below(tmp_path):
    opts = OPTIONS | dict(upper_walls_m=[.004], forearm_walls_m=[.003], static_drives=[("j2_shoulder",-50,.8)])
    result = compare_scenarios(CASES, **opts)
    limit = result["selected"]["motor_holding_torque_envelope"]["joints"]["j2_shoulder"]["required_nm"]
    equal = compare_scenarios(CASES, **opts, motor_standstill_ratings=[("j2_shoulder", limit)])
    assert equal["selected"]["motor_holding_torque_envelope"]["joints"]["j2_shoulder"]["spare_nm"] == 0
    below = math.nextafter(limit, 0)
    result = compare_scenarios(CASES, **opts, motor_standstill_ratings=[("j2_shoulder", below)],
                               export_directory=tmp_path/"bundle")
    assert result["selected"] is None and result["common_count"] == 0 and not (tmp_path/"bundle").exists()
    assert result["candidates"][0]["failed_scenarios"]["forward"][0]["spare_nm"] == below-limit


@pytest.mark.parametrize("ratings", [[("x",1)], [("j2_shoulder",0)], [("j2_shoulder",float("nan"))],
                                    [("j2_shoulder",float("inf"))], [("j2_shoulder",1)]*2])
def test_invalid_motor_ratings(ratings):
    with pytest.raises(ValueError, match="rating"):
        compare_scenarios(CASES, **OPTIONS, static_drives=[("j2_shoulder",-3,.7)], motor_standstill_ratings=ratings)


def test_rejected_stock_ratio_witness_and_signed_drive_rerun():
    joint = "j2_shoulder"
    cases = [("side",[0,0,-.08]), ("forward",[.04,0,.02])]
    opts = OPTIONS | dict(upper_walls_m=[.004], forearm_walls_m=[.004], stress_limit_pa=2e6,
                          tool_limit_m=80e-6, required_reserve_kg=.2, wall_undersize_m=(.0001,.0001),
                          motor_standstill_ratings=[(joint,.87), ("j1_base_yaw",1.)])
    drives = [("j1_base_yaw",5,.5)]
    result = compare_scenarios(cases, **opts, static_drives=drives+[(joint,-50,.8)])
    assert result["selected"] is None
    gear = result["candidates"][0]["minimum_reductions"]
    assert gear["j1_base_yaw"]["minimum_abs_ratio"] == 1
    step = gear[joint]["minimum_abs_ratio"]
    assert step == pytest.approx(50.36526812315391, abs=1e-12)
    witness = gear[joint]["governing_witness"]
    assert (witness["scenario"], witness["load_case"], witness["pose"]) == ("forward","reserve","extended")
    rerun = compare_scenarios(cases, **opts, static_drives=drives+[(joint,-step,.8)])
    assert rerun["selected"]["motor_holding_torque_envelope"]["joints"][joint]["required_nm"] <= .87
    assert rerun["selected"]["minimum_reductions"][joint] == gear[joint]


def test_ratio_float_rounding_and_unrepresentable_bound():
    from fractions import Fraction
    from projects.manipulator.payload_scenarios import _minimum_reduction
    for torque, rating, factor in [(0.,1.,.5), (1.,.3,.7), (8e-323,2.,5e-324), (2.,2.,1.)]:
        ratio = _minimum_reduction(torque, rating, factor)
        bound = max(1, Fraction(torque)/(Fraction(rating)*Fraction(factor)))
        assert Fraction(ratio) >= bound and torque/(ratio*factor) <= rating
    assert _minimum_reduction(1.,5e-324,5e-324) is None


def test_gear_speed_ceiling_and_combined_static_interval():
    joint = "j2_shoulder"
    opts = OPTIONS | dict(upper_walls_m=[.004], forearm_walls_m=[.004], stress_limit_pa=2e6,
                          tool_limit_m=80e-6, required_reserve_kg=.2, motor_standstill_ratings=[(joint,.87)],
                          motor_speed_checks=[(joint,2.,101.)])
    cases = [("forward",[.04,0,.02])]
    for ratio, torque_ok, speed_ok in [(-50,False,True), (-50.5,True,True), (-51,True,False)]:
        r = compare_scenarios(cases, **opts, static_drives=[(joint,ratio,.8)])
        c = r["candidates"][0]
        interval = c["reduction_intervals"][joint]
        assert interval["minimum_abs_ratio"] == pytest.approx(50.36526812315391)
        assert interval["maximum_abs_ratio"] == 50.5 and interval["feasible"]
        check = r["scope"]["drive_speed_checks"][joint]
        assert check["passes"] == speed_ok and check["required_motor_rad_s"] == abs(ratio)*2.
        assert c["failed_drive_speeds"] == ([] if speed_ok else [joint])
        assert (not c["failed_scenarios"]) == torque_ok
        assert bool(r["selected"]) == (torque_ok and speed_ok)
    r = compare_scenarios(cases, **(opts | dict(motor_speed_checks=[(joint,2.,100.)])), static_drives=[(joint,50,.8)])
    assert not r["candidates"][0]["reduction_intervals"][joint]["feasible"]


def test_speed_only_bounds_zero_speed_and_validation():
    from projects.manipulator.payload_scenarios import _drive_speed_checks
    joint = "j2_shoulder"
    drives = {joint:(-50.,.8)}
    assert _drive_speed_checks([(joint,0,1)],drives)[joint]["maximum_abs_ratio"] is None
    check = _drive_speed_checks([(joint,2.,math.nextafter(100.,0))],drives)[joint]
    assert not check["passes"] and check["maximum_abs_ratio"] < 50
    for rows in [[(joint,-1,1)], [(joint,1,0)], [(joint,1,float("inf"))], [("bad",1,2)], [(joint,1,1)]*2]:
        with pytest.raises(ValueError,match="speed"):
            _drive_speed_checks(rows,drives)
    result = compare_scenarios(CASES, **OPTIONS, static_drives=[(joint,50,.8)], motor_speed_checks=[(joint,2.,101.)])
    assert result["selected"]["reduction_intervals"][joint] == dict(minimum_abs_ratio=1., maximum_abs_ratio=50.5, feasible=True)


def test_output_torque_utilization_and_absolute_spare_pick_different_joints():
    opts = dict(upper_walls_m=[.0012], forearm_walls_m=[.0012],
                stress_limit_pa=1e8, tool_limit_m=.0008, limits_nm=[50,180,150,50,52,50],
                waypoints={"upright": [0,1.5707963267948966,0,0,0,0], "extended": [0]*6},
                target_kg=20., required_reserve_kg=1., wall_undersize_m=(.0001,.0001))
    envelope = compare_scenarios([("center", [0,0,0])], **opts)["selected"]["holding_torque_envelope"]
    assert envelope["highest_utilization_joint"] == "j2_shoulder"
    assert envelope["least_spare_joint"] == "j5_wrist_pitch"
    shoulder = envelope["joints"]["j2_shoulder"]
    wrist = envelope["joints"]["j5_wrist_pitch"]
    assert shoulder["utilization"] == pytest.approx(126.0229487904 * 1.3 / 180)
    assert wrist["spare_nm"] == pytest.approx(52 - 33.3585389696 * 1.3)
    assert shoulder["spare_nm"] > wrist["spare_nm"] and shoulder["utilization"] > wrist["utilization"]
    for joint in (shoulder, wrist):
        w = joint["governing_witness"]
        assert (w["scenario"], w["load_case"], w["payload_kg"], w["endpoint"], w["pose"]) == (
            "center", "reserve", 21., "nominal", "extended")


def test_shared_reduction_bounds_replay_with_signed_ratios_and_conflicting_speed():
    a,b = "j2_shoulder","j3_elbow"
    opts = dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],stress_limit_pa=21e6, tool_limit_m=.001,
                limits_nm=[50,180,121.55,50,60,50],target_kg=21.,waypoints={"extended":[0]*6},
                motor_standstill_ratings=[(a,4.),(b,3.)],shared_reduction_joints=[a,b])
    def run(ratio, elbow_speed):
        return compare_scenarios([("center",[0,0,0])],**opts,static_drives=[(a,-ratio,.8),(b,ratio,.8)],
                                 motor_speed_checks=[(a,1.,70.),(b,2.,elbow_speed)])
    r = run(52.,110.)
    x = r["selected"]["shared_reduction_interval"]
    assert x["feasible"] and x["minimum_abs_ratio"] == pytest.approx(163.8298334275/(4.*.8))
    assert x["maximum_abs_ratio"] == 55. and x["lower_limiting_joints"] == [a] and x["upper_limiting_joints"] == [b]
    assert run(x["minimum_abs_ratio"],110.)["selected"] is not None
    assert run(55.,110.)["selected"] is not None and run(math.nextafter(55.,math.inf),110.)["selected"] is None
    impossible = run(52.,100.)["candidates"][0]["shared_reduction_interval"]
    assert impossible["maximum_abs_ratio"] == 50. and not impossible["feasible"]


def test_shared_ratio_unbounded_speed_and_tied_lower_limits():
    from projects.manipulator.payload_scenarios import _shared_reduction
    row = dict(minimum_abs_ratio=4.,maximum_abs_ratio=None)
    result = _shared_reduction({"a":row,"b":row},["a","b"])
    assert result["feasible"] and result["upper_limiting_joints"] == [] and result["lower_limiting_joints"] == ["a","b"]


def test_discrete_shared_reductions_replay_at_both_bounds_without_picking_one():
    a,b = "j2_shoulder","j3_elbow"
    opts = dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],stress_limit_pa=21e6,tool_limit_m=.001,
                limits_nm=[50,180,121.55,50,60,50],target_kg=21.,waypoints={"extended":[0]*6},
                static_drives=[(a,-52.,.8),(b,52.,.8)],motor_standstill_ratings=[(a,4.),(b,3.)],
                motor_speed_checks=[(a,1.,70.),(b,2.,110.)],shared_reduction_joints=[a,b])
    cases = [("center",[0,0,0])]
    probe = compare_scenarios(cases,**opts)["selected"]["shared_reduction_interval"]
    lo,hi = probe["minimum_abs_ratio"],probe["maximum_abs_ratio"]
    ratios = [hi,52.,lo,hi,math.nextafter(hi,math.inf),math.nextafter(lo,0.)]
    span = compare_scenarios(cases,**opts,shared_reduction_candidates=ratios)["selected"]["shared_reduction_interval"]
    assert span["catalog_abs_ratios"] == sorted(set(ratios)) and span["viable_abs_ratios"] == [lo,52.,hi]
    from fractions import Fraction
    raw = compare_scenarios(cases,**opts)["selected"]["minimum_reductions"]
    for ratio in span["catalog_abs_ratios"]:
        exact_torque_ok = all(Fraction(raw[j]["required_joint_nm"]) <= Fraction(ratio)*Fraction(.8)*rating
                              for j,rating in ((a,4),(b,3)))
        assert (ratio in span["viable_abs_ratios"]) == (exact_torque_ok and 2*ratio <= 110.)
    for ratio in span["viable_abs_ratios"]:
        replay = compare_scenarios(cases,**(opts | {"static_drives":[(a,-ratio,.8),(b,ratio,.8)]}))
        assert replay["selected"] is not None


@pytest.mark.parametrize("catalog",[[],[-52.],[.99],[math.inf],[math.nan],[True]])
def test_shared_ratio_catalog_requires_finite_reduction_magnitudes(catalog):
    with pytest.raises(ValueError,match="catalog"):
        compare_scenarios(CASES,**OPTIONS,shared_reduction_candidates=catalog,
                          shared_reduction_joints=["j2_shoulder","j3_elbow"],
                          static_drives=[("j2_shoulder",52.,.8),("j3_elbow",52.,.8)],
                          motor_standstill_ratings=[("j2_shoulder",4.),("j3_elbow",3.)],
                          motor_speed_checks=[("j2_shoulder",1.,70.),("j3_elbow",2.,110.)])


def test_shared_ratio_motor_use_matches_signed_drive_replays_and_distinct_ratings():
    a,b = "j2_shoulder","j3_elbow"
    opts = dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],stress_limit_pa=21e6,tool_limit_m=.001,
                limits_nm=[50,180,121.55,50,60,50],target_kg=21.,waypoints={"extended":[0]*6},
                static_drives=[(a,-52.,.8),(b,52.,.75)],motor_standstill_ratings=[(a,4.),(b,3.)],
                motor_speed_checks=[(a,1.,70.),(b,2.,110.)],shared_reduction_joints=[a,b])
    cases = [("center",[0,0,0])]
    r = compare_scenarios(cases,**opts,shared_reduction_candidates=[51.,52.,55.,56.])
    span = r["selected"]["shared_reduction_interval"]
    rows = span["candidate_drive_demands"]
    assert [v["abs_ratio"] for v in rows if v["passes"]] == span["viable_abs_ratios"] == [52.,55.]
    for item in rows:
        ratio = item["abs_ratio"]
        for joint, speed, cap, rating, factor in [(a,1.,70.,4.,.8),(b,2.,110.,3.,.75)]:
            hit = item["joints"][joint]
            output = r["selected"]["holding_torque_envelope"]["joints"][joint]["required_nm"]
            assert hit["motor_holding_nm"] == pytest.approx(output / (factor * ratio))
            assert hit["holding_utilization"] == pytest.approx(output / (factor * ratio * rating))
            assert hit["motor_speed_rad_s"] == speed * ratio and hit["speed_utilization"] == speed * ratio / cap
        if item["passes"]:
            replay = compare_scenarios(cases,**(opts | {"static_drives":[(a,-ratio,.8),(b,ratio,.75)]}))
            for joint in (a,b):
                actual = replay["selected"]["motor_holding_torque_envelope"]["joints"][joint]
                assert item["joints"][joint]["motor_holding_nm"] == pytest.approx(actual["required_nm"])


def test_catalog_motor_headroom_exact_boundary_and_separate_caps():
    from projects.manipulator.payload_scenarios import _catalog_drive_demands
    row = dict(minimum_reductions={"a":dict(required_joint_nm=12., minimum_abs_ratio=3.)})
    speeds = {"a":dict(required_joint_rad_s=3., motor_limit_rad_s=16., maximum_abs_ratio=16/3)}
    args = (4.,["a"],row,{"a":(-4.,.5)},{"a":8.},speeds)
    assert _catalog_drive_demands(*args,.25,.25)["passes"]
    for hold, speed in [(math.nextafter(.25,1.),.25),(.25,math.nextafter(.25,1.))]:
        axis = _catalog_drive_demands(*args,hold,speed)["joints"]["a"]
        assert axis["holding_passes"] == (hold == .25) and axis["speed_passes"] == (speed == .25)


def test_catalog_reserves_keep_only_middle_ratio_in_twenty_one_kg_example():
    a,b = "j2_shoulder","j3_elbow"
    opts = dict(upper_walls_m=[.0012],forearm_walls_m=[.0012],stress_limit_pa=21e6,tool_limit_m=.001,
                limits_nm=[50,180,121.55,50,60,50],target_kg=21.,waypoints={"extended":[0]*6},
                static_drives=[(a,-52.,.8),(b,52.,.8)],motor_standstill_ratings=[(a,4.),(b,3.)],
                motor_speed_checks=[(a,1.,70.),(b,2.,110.)],shared_reduction_joints=[a,b],
                shared_reduction_candidates=[52,53,54,55])
    cases = [("center",[0,0,0])]
    span = compare_scenarios(cases,**opts)["selected"]["shared_reduction_interval"]
    assert span["viable_abs_ratios"] == [52,53,54,55]
    filtered = compare_scenarios(cases,**opts,catalog_holding_headroom=.02,catalog_speed_headroom=.02)
    assert filtered["selected"]["shared_reduction_interval"]["viable_abs_ratios"] == [53]
    with pytest.raises(ValueError,match="headroom"):
        compare_scenarios(cases,**opts,catalog_speed_headroom=1.1)


def test_shared_reduction_catalog_joint_play_at_extended_tool_origin():
    a, b = "j2_shoulder", "j3_elbow"
    opts = dict(upper_walls_m=[.0012], forearm_walls_m=[.0012], stress_limit_pa=21e6,
                tool_limit_m=.001, limits_nm=[50,180,121.55,50,60,50], target_kg=21.,
                waypoints={"extended":[0]*6}, static_drives=[(a,-52.,.8),(b,52.,.8)],
                motor_standstill_ratings=[(a,4.),(b,3.)], motor_speed_checks=[(a,1.,70.),(b,2.,110.)],
                shared_reduction_joints=[a,b], shared_reduction_candidates=[52,55])
    spans = [(52,a,.001),(52,b,.001),(55,a,.004),(55,b,.004)]
    def run(limit, **kw):
        return compare_scenarios([("center",[0,0,0])], **opts, catalog_backlash=spans,
                                 catalog_backlash_limit_m=limit, **kw)["selected"]["shared_reduction_interval"]
    result = run(.0008)
    assert result["viable_abs_ratios"] == [52]
    low, high = [item["tool_origin_backlash"] for item in result["candidate_drive_demands"]]
    assert low["continuous_play_upper_bound"]["error_m"] < .0008 < high["observed_corner_max"]["error_m"]
    assert high["observed_corner_max"]["pose"] == "extended"
    assert run(.0008, catalog_backlash_tcp_m=[0.,0.,0.]) == result
    angular = run(.0008, catalog_backlash_orientation_limit_rad=.00075)
    assert angular["viable_abs_ratios"] == []
    sweep = angular["candidate_drive_demands"][0]["tool_origin_backlash"]
    assert sweep["verdict"] == "bounded_within_limit"
    assert sweep["frame_orientation"]["observed_corner_max"]["error_rad"] == pytest.approx(.001)
    assert sweep["frame_orientation"]["verdict"] == "observed_exceedance"
    assert run(.0008, catalog_backlash_orientation_limit_rad=.001)["viable_abs_ratios"] == [52]
    axial = run(.0008, catalog_backlash_pointing=[0.,0.,1.,0.])
    assert axial["viable_abs_ratios"] == [52]
    transverse = run(.0008, catalog_backlash_pointing=[1.,0.,0.,.00075])
    assert transverse["viable_abs_ratios"] == []
    direction = transverse["candidate_drive_demands"][0]["tool_origin_backlash"]["axis_pointing"]
    assert direction["observed_corner_max"]["pointing_error_rad"] == pytest.approx(.001)
    offset = run(.0008, catalog_backlash_tcp_m=[.35,0.,0.])
    assert offset["viable_abs_ratios"] == []
    sweep = offset["candidate_drive_demands"][0]["tcp_backlash"]
    assert sweep["tcp_tool_local_m"] == [.35,0.,0.]
    assert sweep["observed_corner_max"]["error_m"] == pytest.approx(.000853480734)
    assert sweep["verdict"] == "observed_exceedance"
    with pytest.raises(ValueError, match="TCP requires"):
        run(.0008, catalog_backlash_tcp_m=[float("nan"),0.,0.])
    between = (low["observed_corner_max"]["error_m"] + low["continuous_play_upper_bound"]["error_m"])/2
    uncertain = run(between)
    assert uncertain["candidate_drive_demands"][0]["tool_origin_backlash"]["verdict"] == "inconclusive"
    assert uncertain["viable_abs_ratios"] == []
    with pytest.raises(ValueError, match="Missing catalog backlash"):
        compare_scenarios([("center",[0,0,0])], **opts, catalog_backlash=spans[:-1], catalog_backlash_limit_m=.0008)


def test_service_window_intersection_selects_common_stock_across_payload_centers():
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.002,.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6})
    r = compare_scenarios([("centered",[0,0,0]),("forward",[.08,0,0])],**opts)
    assert r["common_count"] == 1 and r["selected"]["forearm_wall_m"] == .003
    thin, thick = r["candidates"]
    assert thin["service_intervals_by_scenario"]["centered"]["max_payload_kg"] == pytest.approx(27.92356525)
    assert not thin["common_service_interval"]["requested_covered"] and set(thin["failed_scenarios"]) == {"forward"}
    span = thick["common_service_interval"]
    assert span["requested_covered"] and span["max_payload_kg"] == pytest.approx(27.39847873)
    w = span["upper_witness"]
    assert (w["scenario"],w["pose"],w["endpoint"],w["constraint"]) == ("forward","extended","both_reduced","elastic_backlash")
    assert "service_payload_headroom_frontier" not in r["scope"]


def test_disjoint_service_intervals_preserve_conflicting_scenario_witnesses():
    from projects.manipulator.payload_scenarios import _common_service_interval
    def span(lo,hi):
        return dict(feasible=True,min_payload_kg=lo,max_payload_kg=hi,
                    lower_witness={"payload_kg":lo}, upper_witness={"payload_kg":hi} if hi is not None else None)
    result = _common_service_interval({"a":span(5,None),"b":span(0,4)}, {"a":[0,0,0],"b":[1,0,0]},[3,4])
    assert not result["feasible"] and not result["requested_covered"]
    assert result["min_payload_kg"] is None and result["max_payload_kg"] is None
    assert result["lower_witness"]["scenario"] == "a" and result["upper_witness"]["scenario"] == "b"
    assert result["upper_payload_headroom_kg"] is None
    unbounded = _common_service_interval({"a":span(0,None)}, {"a":[0,0,0]}, [3,4])
    assert unbounded["requested_covered"] and unbounded["upper_payload_headroom_kg"] is None
    lower_miss = _common_service_interval({"a":span(5,8)}, {"a":[0,0,0]}, [3,4])
    assert not lower_miss["requested_covered"] and lower_miss["upper_payload_headroom_kg"] == 4


def test_continuous_center_segment_qualifies_service_checks_and_midpoint_replay():
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6})
    cases = [("centered",[0,0,0]),("forward",[.08,0,0]),("midpoint",[.04,0,0])]
    selected = compare_scenarios(cases,**opts,service_com_segment=["centered","forward"])["selected"]
    segment = selected["service_com_segment"]
    assert segment["interval"]["requested_covered"] and segment["interval"]["upper_witness"]["scenario"] == "forward"
    assert segment["interval"]["max_payload_kg"] == pytest.approx(27.39847873)
    assert selected["service_intervals_by_scenario"]["midpoint"]["max_payload_kg"] == pytest.approx(29.74648364)
    with pytest.raises(ValueError,match="two distinct"):
        compare_scenarios(cases,**opts,service_com_segment=["centered","unknown"])


def test_planar_and_volumetric_center_hulls_with_interior_mass_replay():
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6})
    cases = [("centered",[0,0,0]),("forward",[.08,0,0]),("side",[0,0,.06]),("inside",[.02,0,.015])]
    tri = ["centered","forward","side"]
    stock = compare_scenarios(cases,**opts,service_com_hull=tri)["selected"]
    hull = stock["service_com_hull"]
    assert hull["affine_dimension"] == 2 and list(hull["generators_tool_m"]) == tri
    assert hull["interval"]["requested_covered"] and hull["interval"]["max_payload_kg"] == pytest.approx(27.39847873)
    assert stock["service_intervals_by_scenario"]["inside"]["max_payload_kg"] == pytest.approx(31.07815731)
    volume = compare_scenarios(cases+[("top",[0,.04,0])],**opts,service_com_hull=tri+["top"])["selected"]
    assert volume["service_com_hull"]["affine_dimension"] == 3
    with pytest.raises(ValueError,match="noncollinear"):
        compare_scenarios(cases+[("mid",[.04,0,0])],**opts,service_com_hull=["centered","mid","forward"])


def test_service_com_travel_brackets_payload_capacity_and_replays_both_sides():
    from projects.manipulator.wall_sizing import select_walls
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.002],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6})
    origin = [("center",[0,0,0])]
    def run(distance):
        return compare_scenarios(origin,**opts,service_com_travel=("center",distance,0,0))["selected"]["service_com_travel"]
    sized = run(.08)
    assert sized["qualified_travel_m"] == pytest.approx(.047952880859375)
    assert sized["bracket_width_m"] == pytest.approx(.08/2**16)
    for key,expected in (("qualified_endpoint",True),("first_excluded_sample",False)):
        endpoint = sized[key]
        replay = select_walls(**opts,payload_com_m=endpoint["center_tool_m"])["candidates"][0]
        assert replay["service_payload_range"]["passes"] == expected
        assert replay["wall_endpoint_elastic_play_payload_interval"]["upper_witness"]["constraint"] == "elastic_backlash"
    inside = run(.04)
    assert inside["qualified_travel_m"] == .04 and inside["first_excluded_sample"] is None
    with pytest.raises(ValueError,match="nonzero finite"):
        run(0.)


def test_mass_travel_frontier_shows_cost_of_full_com_motion_and_dominance():
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.002,.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6},compare_com_travel=True)
    def run(dx):
        return compare_scenarios([("origin",[0,0,0])], **opts,service_com_travel=["origin",dx,0,0])
    r = run(.08)
    light, heavy = r["mass_travel_frontier"]
    assert light["qualified_travel_m"] == pytest.approx(.047952881) and not light["full_travel_covered"]
    assert heavy["qualified_travel_m"] == .08 and heavy["full_travel_covered"]
    assert heavy["arm_link_mass_kg"]-light["arm_link_mass_kg"] == pytest.approx(.097192108)
    assert r["selected"]["forearm_wall_m"] == .002
    short = run(.04)
    assert len(short["mass_travel_frontier"]) == 1 and short["mass_travel_frontier"][0]["forearm_wall_m"] == .002
    assert len(short["candidates"]) == 2


def test_minimum_com_travel_gates_selection_and_export(tmp_path):
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.002,.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001], service_com_travel=["center",.08,0,0],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6})
    cases = [("center",[0,0,0])]
    blocked = compare_scenarios(cases,**(opts | {"forearm_walls_m":[.002]}),min_com_travel_m=.06,
                                export_directory=tmp_path/"excluded")
    assert blocked["selected"] is None and blocked["common_count"] == 0 and not (tmp_path/"excluded").exists()
    failed = blocked["candidates"][0]["required_com_travel"]["endpoint"]
    assert not failed["covered"] and failed["interval"]["max_payload_kg"] == pytest.approx(24.35933384)
    with pytest.raises(ValueError, match="within"):
        compare_scenarios(cases,**opts,min_com_travel_m=.081)
    from geometry.cad_export.kernel import find_kernel
    if find_kernel() is None:
        pytest.skip("optional CAD kernel required")
    path = tmp_path/"stroke"
    r = compare_scenarios(cases,**opts,min_com_travel_m=.06,export_directory=path)
    assert r["common_count"] == 1 and r["selected"]["forearm_wall_m"] == .003
    gate = r["selected"]["required_com_travel"]
    assert gate["endpoint"]["center_tool_m"] == [.06,0,0]
    assert gate["endpoint"]["interval"]["max_payload_kg"] == pytest.approx(28.5242431)
    assert json.loads((path/"manifest.json").read_text())["payload_scenario_qualification"]["required_com_travel"] == gate


def test_stroke_motor_gate_uses_service_mass_center_corners_and_margin():
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],service_com_travel=["center",.08,0,0],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6},min_com_travel_m=.06,
                static_drives=[("j2_shoulder",-50,.8)],stroke_motor_hold=True)
    def run(rating):
        return compare_scenarios([("center",[0,0,0])],**opts,motor_standstill_ratings=[("j2_shoulder",rating)])
    r = run(5.)
    gate = r["candidates"][0]["required_com_travel"]
    assert gate["endpoint"]["covered"] and not gate["passes"] and r["selected"] is None
    motor = gate["motor_holding"]["joints"]["j2_shoulder"]
    assert motor["required_nm"] == pytest.approx(5.361850314) and motor["spare_nm"] < 0
    witness = motor["governing_witness"]
    assert (witness["scenario"],witness["load_case"],witness["payload_kg"],witness["endpoint"]) == (
           "stroke_end","service_max",25.,"nominal")
    assert motor["required_nm"] == pytest.approx(abs(motor["min_nm"])*1.3)
    assert run(motor["required_nm"])["selected"]["required_com_travel"]["passes"]


def test_stroke_ratio_catalog_replays_working_ratio_and_speed_boundary():
    joint = "j2_shoulder"
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[(joint,.001)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],service_com_travel=["center",.08,0,0],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6},min_com_travel_m=.06,
                motor_standstill_ratings=[(joint,5.)],stroke_motor_hold=True,motor_speed_checks=[(joint,2.,110.)],
                stroke_ratio_candidates=[(joint,x) for x in (56,55,54,50,54)])
    def run(ratio):
        return compare_scenarios([("center",[0,0,0])],**opts,static_drives=[(joint,-ratio,.8)])
    for invalid in (50.,56.):
        r = run(invalid)
        assert r["selected"] is None
        span = r["candidates"][0]["required_com_travel"]["motor_holding"]["joints"][joint]["stroke_ratio_catalog"]
        assert span["minimum_abs_ratio"] == pytest.approx(214.474012565/(5*.8))
        assert span["maximum_abs_ratio"] == 55 and span["viable_abs_ratios"] == [54,55]
    filtered = compare_scenarios([("center",[0,0,0])],**(opts | {
        "stroke_ratio_candidates":[(joint,x) for x in (54,54.5,55)],
        "catalog_holding_headroom":.01, "catalog_speed_headroom":.005}), static_drives=[(joint,-50,.8)])
    catalog = filtered["candidates"][0]["required_com_travel"]["motor_holding"]["joints"][joint]["stroke_ratio_catalog"]
    assert catalog["viable_abs_ratios"] == [54.5]
    slow, middle, fast = catalog["candidate_demands"]
    assert not slow["holding_passes"] and slow["speed_passes"]
    assert fast["holding_passes"] and not fast["speed_passes"]
    assert middle["holding_spare_nm"] == pytest.approx(5-214.474012565/(54.5*.8))
    assert middle["speed_spare_rad_s"] == 1. and middle["passes"]
    part_opts = opts | dict(stroke_ratio_candidates=None, static_drives=[(joint,-50,.8)],
                            catalog_holding_headroom=.01, catalog_speed_headroom=.005,
                            stroke_gearbox_parts=[(joint,"B",54.5,.82),(joint,"A",54.5,.78)])
    original = compare_scenarios([("center",[0,0,0])],**part_opts)
    parts = original["candidates"][0]["required_com_travel"]["motor_holding"]["joints"][joint]["stroke_gearbox_parts"]
    assert parts["viable_parts"] == ["B"]
    a,b = parts["candidates"]
    assert a["motor_holding_nm"] == pytest.approx(214.474012565/(54.5*.78))
    assert b["motor_holding_nm"] == pytest.approx(214.474012565/(54.5*.82))
    assert a["speed_spare_rad_s"] == b["speed_spare_rad_s"] == 1.
    assert not parts["output_holding_check_requested"] and b["output_holding_passes"] is None
    demand = parts["required_output_nm"]
    output_opts = part_opts | {"stroke_gearbox_parts":[(joint,n,54.5,.82) for n in ("A","B","C")],
                               "stroke_part_output_ratings":[(joint,"A",math.nextafter(demand,0.)),(joint,"B",demand)]}
    result = compare_scenarios([("center",[0,0,0])],**output_opts)
    checked = result["candidates"][0]["required_com_travel"]["motor_holding"]["joints"][joint]["stroke_gearbox_parts"]
    assert checked["output_holding_check_requested"] and checked["viable_parts"] == ["B"]
    a,b,c = checked["candidates"]
    assert a["motor_passes"] and a["output_holding_passes"] is False
    assert b["output_holding_spare_nm"] == 0. and b["output_holding_passes"] is True
    assert c["motor_passes"] and c["output_holding_passes"] is None and not c["passes"]
    with pytest.raises(ValueError,match="known joint/part"):
        compare_scenarios([("center",[0,0,0])],**(output_opts | {"stroke_part_output_ratings":[(joint,"unknown",220.)]}))
    play_opts = part_opts | {"stroke_gearbox_parts":[(joint,n,54.5,.82) for n in ("A","B","C")],
                             "stroke_part_play":[(joint,"A",.002),(joint,"B",.001)]}
    result = compare_scenarios([("center",[0,0,0])],**play_opts)
    part_check = result["candidates"][0]["required_com_travel"]["motor_holding"]["joints"][joint]["stroke_gearbox_parts"]
    assert part_check["viable_parts"] == ["B"] and part_check["output_play_check_requested"]
    a,b,c = part_check["candidates"]
    assert a["motor_passes"] and a["service_with_part_play"]["max_payload_kg"] == pytest.approx(11.20321431)
    assert b["service_with_part_play"]["max_payload_kg"] == pytest.approx(28.52424310)
    assert b["service_with_part_play"]["upper_witness"]["scenario"] == "stroke_end"
    assert c["motor_passes"] and c["service_with_part_play"] is None and not c["passes"]
    with pytest.raises(ValueError,match="full span"):
        compare_scenarios([("center",[0,0,0])],**(play_opts | {"stroke_part_play":[(joint,"A",-0.1)]}))
    with pytest.raises(ValueError,match="Duplicate"):
        compare_scenarios([("center",[0,0,0])],**(part_opts | {"stroke_gearbox_parts":[(joint,"A",54,.78)]*2}))
    accepted = run(55.)["selected"]
    assert accepted["required_com_travel"]["passes"]
    assert accepted["required_com_travel"]["motor_holding"]["joints"][joint]["required_nm"] == pytest.approx(214.474012565/44)


def test_simultaneous_named_stroke_gearboxes_can_fail_after_both_parts_qualify(tmp_path):
    a,b = "j2_shoulder","j3_elbow"
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[(a,0.)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],service_com_travel=["center",.08,0,0],
                service_payload_range_kg=[10.,25.],waypoints={"extended":[0]*6},min_com_travel_m=.06,
                static_drives=[(a,-55.,.82),(b,55.,.82)], motor_standstill_ratings=[(a,5.),(b,5.)],
                motor_speed_checks=[(a,2.,110.),(b,2.,110.)], stroke_motor_hold=True,
                stroke_gearbox_parts=[(a,"S",55,.82),(b,"E",55,.82)],stroke_part_play=[(a,"S",.001),(b,"E",.001)])
    cases = [("center",[0,0,0])]
    pair = [(a,"S"),(b,"E")]
    result = compare_scenarios(cases,**opts,stroke_assembly_parts=pair)
    holding = result["selected"]["required_com_travel"]["motor_holding"]
    assert all(holding["joints"][j]["stroke_gearbox_parts"]["viable_parts"] == [name] for j,name in pair)
    combo = holding["gearbox_assembly"]
    assert not combo["passes"] and all(combo["drive_checks_pass"].values())
    assert combo["service_interval"]["max_payload_kg"] == pytest.approx(16.77592149)
    assert combo["service_interval"]["upper_witness"]["scenario"] == "stroke_end"
    sized = compare_scenarios(cases,**opts,stroke_assembly_parts=pair,size_stroke_part_play=(b,.001))
    sizing = sized["selected"]["required_com_travel"]["motor_holding"]["gearbox_assembly"]["play_sizing"]
    assert sizing["status"] == "bracketed" and sizing["qualified_full_span_rad"] == pytest.approx(.000299926758)
    assert sizing["excluded_full_span_rad"] - sizing["qualified_full_span_rad"] == pytest.approx(.001/2**14)
    from projects.manipulator.wall_sizing import select_walls
    for key, expected in (("qualified_full_span_rad",True),("excluded_full_span_rad",False)):
        replay = select_walls(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=25.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[(a,.001),(b,sizing[key])],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],payload_com_m=(.06,0,0),
                waypoints={"extended":[0]*6})
        assert (replay["selected"] is not None) == expected
    blocked = compare_scenarios(cases,**opts,stroke_assembly_parts=pair,require_stroke_assembly=True,
                                export_directory=tmp_path/"blocked")
    assert blocked["common_count"] == 0 and blocked["selected"] is None and not (tmp_path/"blocked").exists()
    gate = blocked["candidates"][0]["required_com_travel"]
    assert gate["baseline_stroke_passes"] and not gate["assembly_passes"] and not gate["passes"]
    with pytest.raises(ValueError,match="nominated parts"):
        compare_scenarios(cases,**opts,require_stroke_assembly=True)
    with pytest.raises(ValueError,match="distinct joints"):
        compare_scenarios(cases,**opts,stroke_assembly_parts=[pair[0],pair[0]])
    from geometry.cad_export.kernel import find_kernel
    if find_kernel() is not None:
        path = tmp_path/"qualified"
        result = compare_scenarios(cases,**(opts | {"upper_walls_m":[.003,.004],"stroke_part_play":[(a,"S",.001),(b,"E",.0004)]}),
                                   stroke_assembly_parts=pair,require_stroke_assembly=True,export_directory=path)
        assert result["selected"]["upper_wall_m"] == .004 and result["common_count"] == 1
        manifest = json.loads((path/"manifest.json").read_text())["payload_scenario_qualification"]
        assert manifest["scope"]["required_stroke_assembly"]["parts"] == dict(pair)
        assert manifest["required_com_travel"]["baseline_stroke_passes"] and manifest["required_com_travel"]["assembly_passes"]


def test_equal_play_stroke_sizing_and_forward_boundary():
    from projects.manipulator.wall_sizing import select_walls
    a,b = "j2_shoulder","j3_elbow"
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[(a,0.)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],waypoints={"extended":[0]*6})
    config = dict(service_com_travel=["center",.08,0,0],service_payload_range_kg=[10.,25.],min_com_travel_m=.06,
                  static_drives=[(a,-55.,.82),(b,55.,.82)],motor_standstill_ratings=[(a,5.),(b,5.)],
                  motor_speed_checks=[(a,2.,110.),(b,2.,110.)],stroke_motor_hold=True,
                  stroke_gearbox_parts=[(a,"S",55,.82),(b,"E",55,.82)],stroke_part_play=[(a,"S",.001),(b,"E",.001)],
                  stroke_assembly_parts=[(a,"S"),(b,"E")])
    r = compare_scenarios([("center",[0,0,0])],**opts,**config,size_common_stroke_play=[.001,a,b])
    sized = r["selected"]["required_com_travel"]["motor_holding"]["gearbox_assembly"]["common_play_sizing"]
    assert sized["joints"] == [a,b] and sized["qualified_full_span_rad"] == pytest.approx(.000717041016)
    for key, passes in (("qualified_full_span_rad", True), ("excluded_full_span_rad", False)):
        width = sized[key]
        replay = select_walls(**(opts | dict(target_kg=25.,payload_com_m=(.06,0.,0.),elastic_play_spans=[(a,width),(b,width)])))
        assert (replay["selected"] is not None) == passes
    with pytest.raises(ValueError,match="distinct"):
        compare_scenarios([("center",[0,0,0])],**opts,**config,size_common_stroke_play=[.001,a,a])


def test_manufacturing_play_allowance_qualifies_the_worst_assembly_not_nominal():
    a,b = "j2_shoulder","j3_elbow"
    opts = dict(upper_walls_m=[.003],forearm_walls_m=[.003],target_kg=20.,limits_nm=[300]*6,
                stress_limit_pa=30e6,tool_limit_m=.0008,elastic_play_spans=[(a,0.)],
                elastic_play_limit_m=.0008,wall_undersize_m=[.0001,.0001],waypoints={"extended":[0]*6},
                service_com_travel=["center",.08,0,0],service_payload_range_kg=[10.,25.],min_com_travel_m=.06,
                static_drives=[(a,-55.,.82),(b,55.,.82)],motor_standstill_ratings=[(a,5.),(b,5.)],
                motor_speed_checks=[(a,2.,110.),(b,2.,110.)],stroke_motor_hold=True,require_stroke_assembly=True,
                stroke_gearbox_parts=[(a,"S",55,.82),(b,"E",55,.82)],stroke_part_play=[(a,"S",.0007),(b,"E",.0007)],
                stroke_assembly_parts=[(a,"S"),(b,"E")])
    def run(rows):
        return compare_scenarios([("center",[0,0,0])],**opts,stroke_play_allowances=rows)
    r = run([(a,"S",.00005),(b,"E",.00005)])
    assembly = r["candidates"][0]["required_com_travel"]["motor_holding"]["gearbox_assembly"]
    assert assembly["nominal_passes"] and not assembly["passes"] and r["selected"] is None
    assert assembly["nominal_service_interval"]["max_payload_kg"] == pytest.approx(25.49672683)
    assert assembly["service_interval"]["max_payload_kg"] == pytest.approx(24.04325926)
    assert assembly["worst_full_spans_rad"] == {a:.00075,b:.00075}
    assert run([(a,"S",0.)])["selected"] is not None
    sized_opts = opts | {"stroke_part_play":[(a,"S",.0006),(b,"E",.0007)],"upper_walls_m":[.003,.004]}
    sized = compare_scenarios([("center",[0,0,0])],**sized_opts,stroke_play_allowances=[(a,"S",.00002)],
                              size_common_play_allowance=[.0002,a,b])
    light, heavy = sized["mass_allowance_frontier"]
    assert (light["upper_wall_m"],heavy["upper_wall_m"]) == (.003,.004)
    assert heavy["arm_link_mass_kg"]-light["arm_link_mass_kg"] == pytest.approx(.1298839985)
    assert heavy["qualified_additional_allowance_rad"] == pytest.approx(.000187976074)
    assert light["excluded_additional_allowance_rad"] < heavy["qualified_additional_allowance_rad"]
    assert heavy["upper_payload_witness"]["endpoint"] == "both_reduced"
    budget = sized["selected"]["required_com_travel"]["motor_holding"]["gearbox_assembly"]["common_additional_allowance_sizing"]
    assert budget["starting_upper_spans_rad"] == pytest.approx({a:.00062,b:.0007})
    assert budget["qualified_additional_allowance_rad"] == pytest.approx(.00006474609375)
    from projects.manipulator.wall_sizing import select_walls
    for key, passes in (("qualified_additional_allowance_rad",True),("excluded_additional_allowance_rad",False)):
        inc = budget[key]
        replay = select_walls([.003],[.003],30e6,.0008,[300]*6,target_kg=25.,wall_undersize_m=[.0001,.0001],
                              waypoints=opts["waypoints"],payload_com_m=(.06,0,0),elastic_play_limit_m=.0008,
                              elastic_play_spans=[(a,.00062+inc),(b,.0007+inc)])
        assert (replay["selected"] is not None) == passes
    with pytest.raises(ValueError,match="allowance"):
        run([(a,"S",-1.)])


def test_required_common_additional_play_selects_lightest_qualified_stock():
    shoulder, elbow = "j2_shoulder", "j3_elbow"
    drives = [(shoulder, "S"), (elbow, "E")]
    options = dict(
        upper_walls_m=[.003, .004], forearm_walls_m=[.003], target_kg=20.,
        limits_nm=[300]*6, stress_limit_pa=30e6, tool_limit_m=.0008,
        elastic_play_spans=[(shoulder, 0.)], elastic_play_limit_m=.0008,
        wall_undersize_m=[.0001, .0001], waypoints={"extended": [0]*6},
        service_com_travel=["center", .08, 0, 0], service_payload_range_kg=[10., 25.],
        min_com_travel_m=.06, static_drives=[(shoulder, -55., .82), (elbow, 55., .82)],
        motor_standstill_ratings=[(axis, 5.) for axis, _ in drives],
        motor_speed_checks=[(axis, 2., 110.) for axis, _ in drives], stroke_motor_hold=True,
        stroke_gearbox_parts=[(axis, part, 55., .82) for axis, part in drives],
        stroke_part_play=[(shoulder, "S", .0006), (elbow, "E", .0007)],
        stroke_assembly_parts=drives,
        stroke_play_allowances=[(shoulder, "S", .00002 + .0001), (elbow, "E", .0001)],
    )
    for enforce, expected_wall in [(False, .003), (True, .004)]:
        signed_limits = dict(root_tension_limit_pa=15e6, root_compression_limit_pa=10e6) if enforce else {}
        report = compare_scenarios([("center", [0, 0, 0])], **options, **signed_limits, require_stroke_assembly=enforce,
                                   stroke_stress_range_limit_pa=5.35e6 if enforce else None)
        assert report["selected"]["upper_wall_m"] == expected_wall
        for stock in report["candidates"]:
            assembly = stock["required_com_travel"]["motor_holding"]["gearbox_assembly"]
            assert assembly["worst_full_spans_rad"] == pytest.approx({shoulder: .00072, elbow: .00080})
            assert assembly["nominal_passes"]
            assert assembly["passes"] == (stock["upper_wall_m"] == .004)
            assert assembly["passes"] == (assembly["service_interval"]["max_payload_kg"] >= 25.)
            interval = assembly["service_interval"]
            expected_headroom = (-1.02452592 if stock["upper_wall_m"] == .003 else 2.97813834)
            assert interval["upper_payload_headroom_kg"] == pytest.approx(expected_headroom)
            witness = interval["upper_witness"]
            assert (witness["scenario"], witness["endpoint"], witness["pose"], witness["constraint"]) == (
                "stroke_end", "both_reduced", "extended", "elastic_backlash")
            if enforce:
                replay = select_walls(
                    [witness["upper_wall_m"]], [witness["forearm_wall_m"]], 30e6, .0008, [300]*6,
                    target_kg=witness["payload_kg"], payload_com_m=witness["payload_com_m"],
                    waypoints=options["waypoints"], elastic_play_limit_m=.0008,
                    elastic_play_spans=list(assembly["worst_full_spans_rad"].items()))
                point = replay["candidates"][0]["elastic_backlash_budget"]["poses"]["extended"]
                for term in ("elastic_m", "backlash_bound_m", "combined_bound_m"):
                    assert witness[term] == pytest.approx(point[term], abs=1e-12)
                assert witness["combined_bound_m"] == pytest.approx(witness["shared_limit_m"])
                combined = stock["required_com_travel"]["root_stress_range"]["continuous_service"]
                baseline = combined["baseline"]
                nominated = combined["baseline_and_gearbox_assembly"]
                assert baseline["governing_upper"][0]["source"] == "stress_range"
                expected = 23.97547408 if stock["upper_wall_m"] == .003 else 25.17187638
                assert nominated["upper_payload_kg"] == pytest.approx(expected)
                assert nominated["requested_covered"] == (stock["upper_wall_m"] == .004)
                assert nominated["governing_upper"][0]["source"] == (
                    "gearbox_assembly" if stock["upper_wall_m"] == .003 else "stress_range")
                required = interval["requested_upper_displacement"]
                assert required["payload_kg"] == 25.
                assert (required["scenario"], required["endpoint"], required["pose"]) == (
                    "stroke_end", "both_reduced", "extended")
                direct = select_walls(
                    [stock["upper_wall_m"]-.0001], [.0029], 30e6, .0008, [300]*6,
                    target_kg=25., payload_com_m=(.06, 0, 0), waypoints=options["waypoints"],
                    elastic_play_limit_m=.0008, elastic_play_spans=[(shoulder,.00072), (elbow,.00080)])
                at_25 = direct["candidates"][0]["elastic_backlash_budget"]["poses"]["extended"]
                for term in ("elastic_m", "backlash_bound_m", "combined_bound_m"):
                    assert required[term] == pytest.approx(at_25[term], abs=1e-12)
                assert required["headroom_m"] == pytest.approx(.0008 - at_25["combined_bound_m"], abs=1e-12)
                assert (required["headroom_m"] >= 0) == assembly["passes"]
                stress = interval["requested_upper_root_stress"]
                sw = stress["witness"]
                expected_case = (("upper_reduced", "upper_arm") if stock["upper_wall_m"] == .003
                                 else ("forearm_reduced", "forearm"))
                assert (sw["endpoint"], sw["link"]) == expected_case
                assert (sw["payload_kg"], sw["scenario"], sw["pose"]) == (25., "stroke_end", "extended")
                roots = select_walls(
                    [stock["upper_wall_m"]], [.003], 30e6, .0008, [300]*6, target_kg=25.,
                    payload_com_m=(.06, 0, 0), wall_undersize_m=[.0001,.0001],
                    waypoints=options["waypoints"], **signed_limits)["candidates"][0]["endpoints"]
                governing = roots[sw["endpoint"]]
                assert (sw["upper_wall_m"], sw["forearm_wall_m"]) == (
                    governing["upper_wall_m"], governing["forearm_wall_m"])
                peak = max(point["peak_root_stress_pa"] for point in roots.values())
                assert stress["demand_pa"] == pytest.approx(peak)
                assert stress["headroom_pa"] == pytest.approx(30e6 - peak)
                service = stock["required_com_travel"]["motor_holding"]["service_directional_root_stress"]
                assert service["governing_modes"] == ["compression"]
                assert service["modes"]["compression"]["payload_kg"] == 25.
                assert service["reversing_corner_cases"] == 0 and service["largest_reversal"] is None
                directional = interval["requested_upper_directional_root_stress"]
                assert directional["governing_modes"] == ["compression"]
                for mode, limit in (("compression", 10e6), ("tension", 15e6)):
                    side = directional["modes"][mode]
                    loc = side["witness"]
                    corner = roots[loc["endpoint"]]["root_normal_"+mode]
                    assert (loc["corner"], loc["link"], loc["pose"]) == (
                        corner["corner"], corner["link"], corner["pose"])
                    assert loc["signed_pa"] == pytest.approx(corner["signed_pa"])
                    sign = -1 if mode == "compression" else 1
                    assert side["utilization"] == pytest.approx(sign*corner["signed_pa"]/limit)
            else:
                assert "requested_upper_directional_root_stress" not in interval


def test_zero_directional_allowable_reports_unbounded_utilization_and_ties():
    from projects.manipulator.payload_scenarios import _directional_root_stress

    row = dict(upper_wall_m=.003, forearm_wall_m=.003)
    for mode, signed in (("compression", -1.), ("tension", 1.)):
        row["root_normal_"+mode] = dict(demand_pa=1., signed_pa=signed, spare_pa=-1.,
                                         pose="extended", link="forearm", corner="+y,-z", passes=False)
    limits = dict(root_tension_limit_pa=0., root_compression_limit_pa=0.)
    result = _directional_root_stress({"start":row}, {"start":[0,0,0]}, 25., limits)
    assert set(result["governing_modes"]) == {"tension", "compression"}
    assert all(side["utilization"] is None and not side["passes"] for side in result["modes"].values())


def test_service_stress_reversal_matches_forward_stress_at_interpolated_zero():
    from projects.manipulator.payload_scenarios import _service_directional_root

    def forward(mass, offset=-.45):
        return select_walls([.003], [.0029], 30e6, .0008, [300]*6, target_kg=mass,
                waypoints={"extended":[0]*6}, payload_com_m=(offset,0,0),
                root_tension_limit_pa=15e6, root_compression_limit_pa=10e6,
                report_root_corners=True)["candidates"][0]

    case = dict(payload_com_m=[-.45,0,0], target_endpoints={"nominal":forward(0.)},
                reserve_endpoints={"nominal":forward(5.)})
    result = _service_directional_root({"stroke_start":case}, (0.,5.), {"tension":15e6, "compression":10e6})
    witness = result["largest_reversal"]
    assert result["reversing_corner_cases"] == 4
    assert witness["lower_signed_pa"] < 0 < witness["upper_signed_pa"]
    assert witness["zero_payload_kg"] == pytest.approx(3.3111183624)
    replay = forward(witness["zero_payload_kg"])["root_corner_stresses_pa"]
    assert replay[witness["pose"]][witness["link"]][witness["corner"]] == pytest.approx(0., abs=1e-8)
    opposed = dict(payload_com_m=[-.8,0,0], target_endpoints={"nominal":forward(0., -.8)},
                   reserve_endpoints={"nominal":forward(.1, -.8)})
    low_governs = _service_directional_root({"stroke_start":opposed}, (0.,.1), {"compression":10e6})
    assert low_governs["modes"]["compression"]["payload_kg"] == 0.


def test_maximum_stress_range_pairs_identical_corners_with_and_without_reversal():
    from projects.manipulator.payload_scenarios import _service_directional_root

    def state(a, b, c):
        return dict(upper_wall_m=.003, forearm_wall_m=.003,
                    root_corner_stresses_pa={"extended":{"forearm":{"A":a, "B":b, "C":c}}},
                    root_normal_tension=dict(demand_pa=max(a,b,c), signed_pa=max(a,b,c)))

    lower = state(-12., 100., -3.)
    upper = state(-20., 101., 2.)
    case = dict(payload_com_m=[0,0,0], target_endpoints={"nominal":lower}, reserve_endpoints={"nominal":upper})
    report = _service_directional_root({"start":case}, (1.,3.), {"tension":200.})
    result = report["maximum_corner_stress_range"]
    assert report["largest_reversal"]["corner"] == "C"
    assert (result["corner"], result["range_pa"], result["amplitude_pa"], result["mean_pa"]) == ("A", 8., 4., -16.)
    case["reserve_endpoints"] = case["target_endpoints"]
    fixed = _service_directional_root({"start":case}, (1.,1.), {"tension":200.})["maximum_corner_stress_range"]
    assert fixed["range_pa"] == fixed["amplitude_pa"] == 0.
    assert fixed["mean_pa"] == fixed["lower_signed_pa"] == fixed["upper_signed_pa"]


def test_stroke_stress_range_selects_stock_without_drive_or_directional_allowables():
    options = dict(upper_walls_m=[.003,.004], forearm_walls_m=[.003], target_kg=20.,
                   wall_undersize_m=[.0001,.0001], stress_limit_pa=30e6, tool_limit_m=.0008,
                   limits_nm=[300]*6, elastic_play_spans=[("j2_shoulder",0.)], elastic_play_limit_m=.0008,
                   waypoints={"extended":[0]*6}, service_com_travel=["center",.08,0,0],
                   min_com_travel_m=.06, service_payload_range_kg=[10.,25.])
    def run(**changes):
        return compare_scenarios([("center",[0,0,0])], **(options | changes))

    assert run()["selected"]["upper_wall_m"] == .003
    result = run(stroke_stress_range_limit_pa=5.35e6)
    assert result["selected"]["upper_wall_m"] == .004
    light, heavy = [row["required_com_travel"]["root_stress_range"] for row in result["candidates"]]
    assert not light["passes"] and light["headroom_pa"] == pytest.approx(-82453.04249)
    assert heavy["passes"] and heavy["headroom_pa"] == pytest.approx(60608.10346)
    for gate, expected in ((light, 14.772332), (heavy, 15.171876)):
        inverse = gate["range_limited_payload"]
        assert inverse["maximum_span_kg"] == pytest.approx(expected)
        witness = inverse["witness"]
        def forward_corner(mass):
            row = select_walls([witness["upper_wall_m"]], [witness["forearm_wall_m"]], 30e6, .0008,
                               [300]*6, target_kg=mass, payload_com_m=witness["payload_com_m"],
                               waypoints=options["waypoints"], report_root_corners=True)["candidates"][0]
            return row["root_corner_stresses_pa"][witness["pose"]][witness["link"]][witness["corner"]]
        start = forward_corner(10.)
        end = inverse["upper_payload_kg"]
        assert abs(forward_corner(end)-start) == pytest.approx(5.35e6, abs=1e-7)
        assert abs(forward_corner(end+1e-5)-start) > 5.35e6
    fixed = run(upper_walls_m=[.004], service_payload_range_kg=[10.,10.], stroke_stress_range_limit_pa=5.35e6)
    fixed_gate = fixed["selected"]["required_com_travel"]["root_stress_range"]
    assert fixed_gate["range_limited_payload"]["maximum_span_kg"] == heavy["range_limited_payload"]["maximum_span_kg"]
    boundary = heavy["witness"]["range_pa"]
    assert run(upper_walls_m=[.004], stroke_stress_range_limit_pa=boundary)["common_count"] == 1
    assert run(upper_walls_m=[.004], stroke_stress_range_limit_pa=math.nextafter(boundary,0.))["selected"] is None
    for invalid in (-1., float("nan"), float("inf")):
        with pytest.raises(ValueError, match="range"):
            run(stroke_stress_range_limit_pa=invalid)


def test_zero_stress_sensitivity_leaves_payload_span_unbounded_even_with_zero_range():
    from projects.manipulator.payload_scenarios import _stress_range_payload_span

    point = dict(upper_wall_m=.003, forearm_wall_m=.004,
                 root_stress_sensitivity=dict(signed_pa_per_kg=0., link="forearm", pose="p", corner="+y,+z"))
    cases = {"start":dict(payload_com_m=[0,0,0], target_endpoints={"nominal":point})}
    span = _stress_range_payload_span(cases, 0., 10.)
    assert span["maximum_span_kg"] is None and span["upper_payload_kg"] is None
    assert span["maximum_abs_pa_per_kg"] == 0.


def test_anchored_service_span_requires_lower_endpoint_and_preserves_ties():
    from projects.manipulator.payload_scenarios import _anchored_service_span

    baseline = dict(feasible=True, min_payload_kg=3., max_payload_kg=8., upper_witness={"pose":"a"})
    slope = dict(upper_payload_kg=8., witness={"pose":"b"})
    tied = _anchored_service_span([5.,8.], slope, {"baseline":baseline})
    assert tied["requested_covered"] and tied["maximum_span_kg"] == 3.
    assert {w["source"] for w in tied["governing_upper"]} == {"baseline","stress_range"}
    blocked = _anchored_service_span([2.,8.], slope, {"baseline":baseline})
    assert not blocked["lower_covered"] and blocked["upper_payload_kg"] is None
    assert blocked["blocking_intervals"] == ["baseline"]
    unbounded = _anchored_service_span([5.,100.], dict(slope,upper_payload_kg=None),
                                       {"baseline":dict(baseline,max_payload_kg=None)})
    assert unbounded["requested_covered"] and unbounded["upper_payload_kg"] is None


def test_replay_motor_and_nominated_output_ratings_at_modelled_payload_upper():
    shoulder, elbow = "j2_shoulder", "j3_elbow"
    parts = [(shoulder,"S"), (elbow,"E")]
    options = dict(upper_walls_m=[.004], forearm_walls_m=[.003], target_kg=20.,
                   wall_undersize_m=[.0001,.0001], stress_limit_pa=30e6, tool_limit_m=.0008,
                   limits_nm=[300]*6, elastic_play_spans=[(shoulder,0.)], elastic_play_limit_m=.0008,
                   waypoints={"extended":[0]*6}, service_com_travel=["center",.08,0,0], min_com_travel_m=.06,
                   stroke_stress_range_limit_pa=5.35e6, stroke_motor_hold=True, require_stroke_assembly=True,
                   static_drives=[(shoulder,-55.,.82),(elbow,55.,.82)], motor_standstill_ratings=[(shoulder,4.77),(elbow,5.)],
                   motor_speed_checks=[(axis,2.,110.) for axis,_ in parts],
                   stroke_gearbox_parts=[(axis,name,55.,.82) for axis,name in parts],
                   stroke_assembly_parts=parts, stroke_part_output_ratings=[(shoulder,"S",215.)],
                   stroke_part_play=[(shoulder,"S",.0006),(elbow,"E",.0007)],
                   stroke_play_allowances=[(shoulder,"S",.00012),(elbow,"E",.0001)])
    def evaluate(upper, **changes):
        return compare_scenarios([("center",[0,0,0])], **(options | changes), service_payload_range_kg=[10.,upper])

    original = evaluate(25., size_stroke_drive_payload=True)
    gate = original["selected"]["required_com_travel"]
    span = gate["root_stress_range"]["continuous_service"]["baseline_and_gearbox_assembly"]
    assert span["upper_payload_kg"] > 25.
    revised = evaluate(span["upper_payload_kg"], size_stroke_holding_ratings=.1)
    assert revised["selected"] is None
    replay = revised["candidates"][0]["required_com_travel"]["motor_holding"]
    sized_ratings = replay["gearbox_assembly"]["holding_rating_sizing"]["joints"]
    shoulder_size = sized_ratings[shoulder]
    assert shoulder_size["minimum_motor_rating_nm"] == pytest.approx(5.32347917)
    assert shoulder_size["minimum_gearbox_output_rating_nm"] == pytest.approx(240.08891057)
    assert not shoulder_size["meets_motor_rating"] and not shoulder_size["meets_gearbox_output_rating"]
    assert sized_ratings[elbow]["meets_gearbox_output_rating"] is None
    better = evaluate(25.17, size_stroke_holding_ratings=.1,
                      motor_standstill_ratings=[(shoulder,5.324),(elbow,5.)],
                      stroke_part_output_ratings=[(shoulder,"S",240.09),(elbow,"E",169.)])
    upgraded = better["selected"]["required_com_travel"]["motor_holding"]["gearbox_assembly"]
    assert upgraded["passes"]
    assert all(r["meets_motor_rating"] and r["meets_gearbox_output_rating"]
               for r in upgraded["holding_rating_sizing"]["joints"].values())
    for motor_report, passes in [(gate["motor_holding"], True), (replay, False)]:
        screen = motor_report["joints"][shoulder]["stroke_gearbox_parts"]
        part = screen["candidates"][0]
        assert screen["holding_witness"]["payload_kg"] == motor_report["service_payload_range_kg"][1]
        assert part["motor_holding_nm"] == pytest.approx(screen["required_output_nm"] / (55.*.82))
        assert part["holding_passes"] == part["output_holding_passes"] == passes
        assert part["speed_passes"]

    sized = gate["drive_payload_sizing"]
    assert sized["status"] == "drive_bracketed"
    low, high = sized["qualified_upper_kg"], sized["excluded_upper_kg"]
    assert 25. < low < high < span["upper_payload_kg"] and high-low < 2e-5
    assert [shoulder,"gearbox_output"] in sized["excluded"]["failures"]
    assert sized["qualified"]["nominated"][shoulder]["required_output_nm"] <= 215.
    assert evaluate(low)["selected"] is not None
    assert evaluate(high)["selected"] is None
    blocked = evaluate(25., size_stroke_drive_payload=True, motor_speed_checks=[(shoulder,2.,109.),(elbow,2.,110.)])
    blocked_gate = blocked["candidates"][0]["required_com_travel"]["drive_payload_sizing"]
    assert blocked_gate["status"] == "anchor_fails_drive_checks"
    assert [shoulder,"nominated_speed"] in blocked_gate["excluded"]["failures"]


@pytest.mark.parametrize(("covered","status"), [(True,"finite_ceiling_required"), (False,"lower_outside_interval")])
def test_stroke_drive_payload_search_needs_a_covered_finite_interval(covered, status):
    from projects.manipulator.payload_scenarios import _size_drive_payload
    span = dict(lower_covered=covered, lower_payload_kg=10., upper_payload_kg=None)
    outcome = _size_drive_payload(stock={}, options={}, centers={}, span=span, drives={}, ratings={},
                                 speeds={}, parts={}, part_ratings={}, assembly={},
                                 holding_headroom=0., speed_headroom=0.)
    assert outcome["status"] == status and outcome["qualified_upper_kg"] is None


def test_required_rating_reserve_gates_stock_on_complete_nominated_ratings():
    shoulder, elbow = "j2_shoulder", "j3_elbow"
    parts = [(shoulder,"S"), (elbow,"E")]
    options = dict(upper_walls_m=[.004], forearm_walls_m=[.003], target_kg=20.,
                   wall_undersize_m=[.0001,.0001], stress_limit_pa=30e6, tool_limit_m=.0008,
                   limits_nm=[300]*6, elastic_play_spans=[(shoulder,0.)], elastic_play_limit_m=.0008,
                   waypoints={"extended":[0]*6}, service_com_travel=["center",.08,0,0], min_com_travel_m=.06,
                   service_payload_range_kg=[10.,25.17], stroke_motor_hold=True, size_stroke_holding_ratings=.1,
                   static_drives=[(shoulder,-55.,.82),(elbow,55.,.82)],
                   motor_standstill_ratings=[(shoulder,5.),(elbow,5.)],
                   motor_speed_checks=[(axis,2.,110.) for axis,_ in parts],
                   stroke_gearbox_parts=[(axis,name,55.,.82) for axis,name in parts],
                   stroke_assembly_parts=parts, stroke_part_output_ratings=[(shoulder,"S",230.)],
                   stroke_part_play=[(shoulder,"S",.0006),(elbow,"E",.0007)])
    def run(**changes):
        return compare_scenarios([("center",[0,0,0])], **(options | changes))

    nominal = run()
    report = nominal["selected"]["required_com_travel"]["motor_holding"]["gearbox_assembly"]["holding_rating_sizing"]
    sized = report["joints"]
    assert report["achievable_common_reserve"]["fraction"] is None
    assert report["achievable_common_reserve"]["missing_output_joints"] == [elbow]
    enforced = run(require_stroke_rating_reserve=True)
    assert enforced["selected"] is None
    gate = enforced["candidates"][0]["required_com_travel"]
    assert gate["assembly_passes"] and not gate["holding_rating_reserve"]["passes"]
    assert set(map(tuple, gate["holding_rating_reserve"]["failures"])) == {
        (shoulder,"motor_reserve"), (shoulder,"gearbox_output_reserve"), (elbow,"gearbox_output_missing")}
    qualified = run(require_stroke_rating_reserve=True,
                    motor_standstill_ratings=[(j,sized[j]["minimum_motor_rating_nm"]) for j,_ in parts],
                    stroke_part_output_ratings=[(j,p,sized[j]["minimum_gearbox_output_rating_nm"]) for j,p in parts])
    assert qualified["selected"]["required_com_travel"]["holding_rating_reserve"]["passes"]
    achieved = qualified["selected"]["required_com_travel"]["motor_holding"]["gearbox_assembly"]["holding_rating_sizing"]["achievable_common_reserve"]
    assert achieved["fraction"] == pytest.approx(.1)
    assert achieved["limiting"]
    with pytest.raises(ValueError, match="size-stroke-holding-ratings"):
        run(require_stroke_rating_reserve=True, size_stroke_holding_ratings=None)


def test_common_holding_reserve_retains_exact_ties_and_reports_signed_overload():
    from fractions import Fraction
    from projects.manipulator.payload_scenarios import _common_holding_reserve

    fractions = {("a","motor"):Fraction(1,10), ("a","gearbox_output"):Fraction(1,10),
                 ("b","motor"):Fraction(1,10)+Fraction(1,10**20)}
    reserve = _common_holding_reserve(fractions, [])
    assert set((r["joint"],r["component"]) for r in reserve["limiting"]) == {("a","motor"),("a","gearbox_output")}
    assert Fraction(reserve["fraction"]) <= Fraction(1,10) < Fraction(math.nextafter(reserve["fraction"],1.))
    fractions["b","motor"] = Fraction(-1,8)
    overloaded = _common_holding_reserve(fractions, [])
    assert overloaded["status"] == "overloaded" and overloaded["fraction"] == -.125
