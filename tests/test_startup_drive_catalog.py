import csv
import json

import pytest

from projects.manipulator.spec import ManipulatorSpec
from projects.manipulator.startup_drive_catalog import main, read_candidate, screen_catalog


def inputs():
    axes = [j.name for j in ManipulatorSpec().joints()]
    sizing = dict(status="assessed",joints={j:dict(required_installed_rating_nm=10.,witness={"pose":"extended"}) for j in axes})
    part = dict(name="unit",ratio=2.,motor_torque_rating_nm=10.,motor_max_speed_rad_s=6.,
                output_torque_rating_nm=10.,blocked_output_transfer_factor=.5)
    catalog = dict(axes={j:dict(required_output_speed_rad_s=3.,drives=[part.copy()]) for j in axes})
    return axes,sizing,catalog


def test_independent_drive_ratings_and_ratio_compatibility_at_equality():
    axes,sizing,catalog=inputs()
    target=catalog["axes"][axes[0]]
    original=target["drives"][0]
    target["allowed_ratios"]=[2.,3.]
    target["drives"] += [dict(original,name="torque",motor_torque_rating_nm=9.),
                         dict(original,name="speed",motor_max_speed_rad_s=5.),
                         dict(original,name="gearbox",output_torque_rating_nm=9.),
                         dict(original,name="output_speed",output_speed_rating_rad_s=2.),
                         dict(original,name="ratio",ratio=1.,motor_torque_rating_nm=30.)]
    result=screen_catalog(sizing,catalog)
    assert result["all_axes_have_passing_drive"]
    row=result["axes"][axes[0]]
    assert row["passing_drives"]==["unit"]
    assert [next(k for k,v in r["checks"].items() if not v) for r in row["drives"][1:]]==[
        "motor_startup_torque","motor_speed","gearbox_output_torque","gearbox_output_speed","compatible_ratio"]
    assert row["drives"][0]["input_inertial_torque_bound_nm"] is None
    target["drives"]=[]
    assert not screen_catalog(sizing,catalog)["all_axes_have_passing_drive"]


def test_input_inertia_is_bounded_and_requires_acceleration():
    axes,sizing,catalog=inputs()
    axis=catalog["axes"][axes[0]]
    axis["drives"][0]["input_inertia_kg_m2"]=.25
    with pytest.raises(ValueError,match="supplied together"):
        screen_catalog(sizing,catalog)
    axis["maximum_abs_startup_acceleration_rad_s2"]=4.
    result=screen_catalog(sizing,catalog)["axes"][axes[0]]["drives"][0]
    assert result["required_motor_torque_nm"]==12.
    assert result["input_inertial_torque_bound_nm"]==2.
    assert result["checks"]["motor_speed"] and not result["checks"]["motor_startup_torque"]
    axis["drives"][0]["motor_torque_rating_nm"]=12.
    assert screen_catalog(sizing,catalog)["all_axes_have_passing_drive"]
    sizing["joints"][axes[1]]["witness"]["governing_combinations"]=[{"accelerations_rad_s2":{axes[0]:-4.5}}]
    with pytest.raises(ValueError,match="below a recorded startup witness"):
        screen_catalog(sizing,catalog)
    axis["maximum_abs_startup_acceleration_rad_s2"]=4.5
    axis["drives"][0]["ratio"]=float("nan")
    with pytest.raises(ValueError,match="ratio"):
        screen_catalog(sizing,catalog)


def test_report_identity_repeated_attachment_rows_and_cli(tmp_path,capsys):
    _,sizing,catalog=inputs()
    dims=dict(outer_height_m=.086,outer_width_m=.048,nominal_wall_m=.0045)
    candidate=dict(dims,required_startup_ratings_by_joint=sizing)
    report=tmp_path/"source.json"
    report.write_text(json.dumps(dict(comparisons=[dict(layout="grip",length_change_m=.004,candidates=[candidate])])))
    path=tmp_path/"source.csv"
    row=dict(dims,layout="grip",length_change_m=.004,startup_rating_sizing_json=json.dumps(sizing))
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=row)
        writer.writeheader()
        writer.writerows([row,row])
    design=tmp_path/"drives.json"
    design.write_text(json.dumps(catalog))
    for source in (report,path):
        main([str(source),str(design),"--layout","grip","--length-change-m",".004","--profile-m",".086",".048",".0045"])
        assert json.loads(capsys.readouterr().out)["all_axes_have_passing_drive"]
    with path.open("a",newline="") as stream:
        csv.DictWriter(stream,fieldnames=row).writerow(dict(row,startup_rating_sizing_json='{"status":"unassessed"}'))
    with pytest.raises(ValueError,match="disagree"):
        read_candidate(path,"grip",.004,tuple(dims.values()))
    with pytest.raises(ValueError,match="No candidate"):
        read_candidate(report,"other",.004,tuple(dims.values()))
    with pytest.raises(ValueError,match="assessed"):
        screen_catalog({"status":"unassessed"},catalog)
    catalog["axes"].pop("j2_shoulder")
    with pytest.raises(ValueError,match="six axes"):
        screen_catalog(sizing,catalog)


def test_motoring_curve_interpolation_exact_boundary_and_missing_inputs():
    axes,sizing,catalog=inputs()
    settings=catalog["axes"][axes[0]]
    base=settings["drives"][0]
    settings["running_points"]=[dict(name="mid",output_speed_rad_s=2.,output_torque_nm=3.),
                                dict(name="last",output_speed_rad_s=3.,output_torque_nm=2.)]
    curve=dict(base,name="curve",running_transfer_efficiency=.5,motor_running_curve=[[2,4],[6,2]])
    settings["drives"]=[curve,dict(curve,name="weak",motor_running_curve=[[2,4],[6,1.9]]),
                        dict(curve,name="uncovered",motor_running_curve=[[2,4],[5,3]]),dict(base,name="missing")]
    result=screen_catalog(sizing,catalog)["axes"][axes[0]]
    assert result["passing_drives"]==["curve"]
    ok,weak,uncovered,missing=[r["running_points"] for r in result["drives"]]
    assert ok["mid"]["available_motor_torque_nm"]==ok["mid"]["required_motor_torque_nm"]==3.
    assert ok["last"]["torque_headroom_nm"]==ok["last"]["motor_curve_output_headroom_nm"]==0.
    assert weak["mid"]["failures"]==["motor_running_torque"]
    assert uncovered["last"]["failures"]==["outside_curve"]
    assert missing["mid"]["failures"]==["missing_curve","missing_running_efficiency"]
    assert uncovered["last"]["available_motor_torque_nm"] is None
    settings["running_points"][0]["output_speed_rad_s"]=4.
    assert "motor_speed" in screen_catalog(sizing,catalog)["axes"][axes[0]]["drives"][0]["running_points"]["mid"]["failures"]


def test_running_curve_validation_and_independent_output_checks():
    axes,sizing,catalog=inputs()
    settings=catalog["axes"][axes[0]]
    part=settings["drives"][0]
    point=dict(name="work",output_speed_rad_s=2.,output_torque_nm=11.)
    settings["running_points"]=[point]
    part.update(running_transfer_efficiency=1.,motor_running_curve=[[0,10],[6,10]],output_speed_rating_rad_s=1.)
    row=screen_catalog(sizing,catalog)["axes"][axes[0]]["drives"][0]
    assert row["running_points"]["work"]["failures"]==["gearbox_output_torque","gearbox_output_speed"]
    part["running_transfer_efficiency"]=1.01
    with pytest.raises(ValueError,match="efficiency"):
        screen_catalog(sizing,catalog)
    part["running_transfer_efficiency"]=1.
    part["motor_running_curve"]=[[3,1],[3,2]]
    with pytest.raises(ValueError,match="strictly increase"):
        screen_catalog(sizing,catalog)
    point["output_speed_rad_s"]=0.
    with pytest.raises(ValueError,match="positive"):
        screen_catalog(sizing,catalog)


def test_duty_rms_uses_squared_torque_time_weighting_and_keeps_independent_checks():
    import math
    axes,sizing,catalog=inputs()
    axis=catalog["axes"][axes[0]]
    axis["running_points"]=[dict(name="move",output_speed_rad_s=2.,output_torque_nm=8.)]
    # 2 N·m for 3 seconds at the motor in hold, 4 N·m for 2 seconds in
    # motion, then 6 seconds unloaded. The mean square is exactly 4.
    axis["duty_cycle"]=dict(running_s={"move":2},hold=dict(duration_s=3,output_torque_nm=2),unloaded_dwell_s=6)
    part=axis["drives"][0]
    part.update(running_transfer_efficiency=1.,motor_running_curve=[[0,5],[6,5]],motor_continuous_torque_nm=2.)
    def screened():
        return screen_catalog(sizing,catalog)["axes"][axes[0]]["drives"][0]
    actual=screened()
    assert actual["passes"] and actual["duty_cycle"]["duration_s"]==11
    assert actual["duty_cycle"]["rms_motor_torque_nm"]==2.
    part["motor_continuous_torque_nm"]=math.nextafter(2.,0.)
    assert screened()["duty_cycle"]["failures"]==["continuous_motor_torque"]
    part["motor_continuous_torque_nm"]=2.
    part["motor_running_curve"]=[[0,3],[6,3]]
    capped=screened()
    assert capped["duty_cycle"]["passes"] and not capped["passes"]
    del part["running_transfer_efficiency"]
    missing=screened()["duty_cycle"]
    assert missing["rms_motor_torque_nm"] is None and "missing_running_torque" in missing["failures"]
    del part["motor_continuous_torque_nm"]
    assert "missing_continuous_torque_rating" in screened()["duty_cycle"]["failures"]


def test_hold_and_unloaded_cycle_peak_limits_and_invalid_durations():
    axes,sizing,catalog=inputs()
    axis=catalog["axes"][axes[0]]
    part=axis["drives"][0]
    part["motor_continuous_torque_nm"]=2.
    axis["duty_cycle"]=dict(hold=dict(duration_s=1,output_torque_nm=11.),unloaded_dwell_s=99.)
    def screened():
        return screen_catalog(sizing,catalog)["axes"][axes[0]]["drives"][0]["duty_cycle"]
    assessment=screened()
    assert assessment["rms_passes"] and assessment["rms_motor_torque_nm"]==pytest.approx(1.1)
    assert assessment["failures"]==["hold_gearbox_output_torque","hold_motor_torque"]
    axis["duty_cycle"]={"unloaded_dwell_s":2}
    part["motor_continuous_torque_nm"]=0.
    assert screened()["passes"] and screened()["rms_motor_torque_nm"]==0.
    for invalid in ({"running_s":{"missing":2}},{"unloaded_dwell_s":-1},{"unloaded_dwell_s":0}):
        axis["duty_cycle"]=invalid
        with pytest.raises(ValueError):
            screened()


def test_synchronized_extra_dwell_chooses_independent_axes_and_replays_boundary():
    import math
    axes,sizing,catalog=inputs()
    for axis,v in catalog["axes"].items():
        v["duty_cycle"]={"hold":{"duration_s":1,"output_torque_nm":2}}
        v["drives"][0]["motor_continuous_torque_nm"]=1. if axis in axes[:2] else 2.
    first=catalog["axes"][axes[0]]["drives"]
    first.extend([dict(first[0],name="slower",motor_continuous_torque_nm=.5),
                  dict(first[0],name="peak_fail",output_torque_rating_nm=2.,motor_continuous_torque_nm=3.)])
    catalog["cycle_timing"]={"maximum_period_s":4.}
    result=screen_catalog(sizing,catalog)
    study=result["cycle_timing"]
    assert not result["all_axes_have_passing_drive"]
    assert study["status"]=="feasible" and study["minimum_extra_unloaded_dwell_s"]==3.
    assert study["current_period_s"]==1 and study["proposed_period_s"]==4 and study["deadline_headroom_s"]==0.
    assert study["bottleneck_axes"]==axes[:2] and study["passing_drives_by_axis"][axes[0]]==["unit"]
    catalog["cycle_timing"]["maximum_period_s"]=math.nextafter(4.,0.)
    assert screen_catalog(sizing,catalog)["cycle_timing"]["status"]=="deadline_exceeded"
    del catalog["cycle_timing"]
    for v in catalog["axes"].values():
        v["duty_cycle"]["unloaded_dwell_s"]=3.
    assert screen_catalog(sizing,catalog)["all_axes_have_passing_drive"]
    for v in catalog["axes"].values():
        v["duty_cycle"]["unloaded_dwell_s"]=math.nextafter(3.,0.)
    assert not screen_catalog(sizing,catalog)["all_axes_have_passing_drive"]


def test_timing_zero_load_zero_rating_missing_periods_and_irremediable_checks():
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={}
    def study():
        return screen_catalog(sizing,catalog)["cycle_timing"]
    assert study()["reason"]=="missing_duty_cycle"
    for v in catalog["axes"].values():
        v["duty_cycle"]={"unloaded_dwell_s":1}
        v["drives"][0]["motor_continuous_torque_nm"]=0.
    v=catalog["axes"][axes[0]]
    assert study()["minimum_extra_unloaded_dwell_s"]==0.
    v["duty_cycle"]["unloaded_dwell_s"]=2
    assert study()["reason"]=="unequal_current_periods"
    v["duty_cycle"]={"hold":{"output_torque_nm":1.,"duration_s":1}}
    assert study()["status"]=="no_eligible_drive" and study()["minimum_extra_unloaded_dwell_s"] is None
    del v["drives"][0]["motor_continuous_torque_nm"]
    assert study()["status"]=="unassessed"
    v["drives"][0]["output_torque_rating_nm"]=0.
    assert study()["status"]=="no_eligible_drive"


def test_cycle_synchronization_uses_decimal_durations_and_deadline():
    axes,sizing,catalog=inputs()
    def timing(dwell_a,dwell_b,cap):
        for i,axis in enumerate(axes):
            v=catalog["axes"][axis]
            v["drives"][0]["motor_continuous_torque_nm"]=4.
            v["duty_cycle"]={"hold":{"output_torque_nm":1.,"duration_s":10. if i==0 else 5.},
                             "unloaded_dwell_s":dwell_a if i==0 else dwell_b}
        catalog["cycle_timing"]={"maximum_period_s":cap}
        return screen_catalog(sizing,catalog)["cycle_timing"]
    for a,b,cap in ((2.297,7.297,12.297),(2.296,7.296,12.296)):
        report=timing(a,b,cap)
        assert report["status"]=="feasible" and report["minimum_extra_unloaded_dwell_s"]==0.
        assert report["current_period_s"]==cap and report["deadline_headroom_s"]==0.
    assert timing(2.297,7.297,12.296)["status"]=="deadline_exceeded"


def test_deadline_rating_upgrade_replays_at_the_exact_period_and_excludes_fixed_failures():
    import math
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={"maximum_period_s":3.}
    for axis,v in catalog["axes"].items():
        v["duty_cycle"]={"hold":{"output_torque_nm":2.,"duration_s":1.}}
        v["drives"][0]["motor_continuous_torque_nm"]=0. if axis==axes[0] else 2.
    drives=catalog["axes"][axes[0]]["drives"]
    drives.extend([dict(drives[0],name="tie"),dict(drives[0],name="blocked",motor_max_speed_rad_s=1.),
                   dict(drives[0],name="unrated")])
    del drives[-1]["motor_continuous_torque_nm"]
    def study():
        return screen_catalog(sizing,catalog)["cycle_timing"]["deadline_rating_sizing"]
    d=study()
    assert d["status"]=="upgrade_required" and d["available_unloaded_extension_s"]==2.
    axis=d["axes"][axes[0]]
    assert axis["minimum_upgrade_drives"]==["unit","tie"]
    assert axis["drives"]["blocked"]["status"]=="blocked"
    assert axis["drives"]["unrated"]["status"]=="unassessed"
    minimum=axis["minimum_upgrade_nm"]
    assert minimum==pytest.approx(math.sqrt(4/3))
    drives[0]["motor_continuous_torque_nm"]=minimum
    assert study()["status"]=="meets_deadline"
    for v in catalog["axes"].values():
        v["duty_cycle"]["unloaded_dwell_s"]=2.
    assert screen_catalog(sizing,catalog)["all_axes_have_passing_drive"]
    drives[0]["motor_continuous_torque_nm"]=math.nextafter(minimum,0.)
    assert not screen_catalog(sizing,catalog)["all_axes_have_passing_drive"]
    catalog["cycle_timing"]["maximum_period_s"]=2.9
    assert study()["status"]=="fixed_cycle_exceeds_deadline" and not study()["axes"]


def test_cost_selection_deadline_installed_ratings_availability_and_cross_axis_ties():
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={"maximum_period_s":4,"cost_selection":{"currency":"USD"}}
    for axis,v in catalog["axes"].items():
        v["duty_cycle"]={"hold":{"duration_s":1,"output_torque_nm":2.}}
        p=v["drives"][0]
        p.update(motor_continuous_torque_nm=1.,unit_cost=.1)
        if axis in axes[:2]:
            v["drives"] += [dict(p,name="tied"),dict(p,name="upgrade",motor_continuous_torque_nm=.9,unit_cost=0.),
                            dict(p,name="unavailable",available=False,unit_cost=0.)]
    def selection():
        return screen_catalog(sizing,catalog)["cycle_timing"]["cost_selection"]
    result=selection()
    assert result["status"]=="minimum_cost" and result["total_cost"]==.6 and result["combination_count"]==4
    first=result["axes"][axes[0]]
    assert first["minimum_cost_drives"]==["unit","tied"]
    assert first["excluded_drives"]=={"upgrade":"upgrade_required","unavailable":"unavailable"}
    parts=catalog["axes"][axes[0]]["drives"]
    parts[1]["unit_cost"]=None
    assert selection()["status"]=="priced_assessed_only"
    assert selection()["axes"][axes[0]]["feasible_drives_missing_cost"]==["tied"]
    del parts[0]["unit_cost"]
    result=selection()
    assert result["status"]=="no_priced_feasible_drive" and result["total_cost"] is None
    catalog["cycle_timing"]["maximum_period_s"]=.5
    assert selection()["status"]=="fixed_cycle_exceeds_deadline"


def test_cost_selection_missing_torque_and_invalid_procurement_inputs():
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={"maximum_period_s":2,"cost_selection":{"currency":"USD"}}
    for v in catalog["axes"].values():
        v["duty_cycle"]={"unloaded_dwell_s":1.}
        v["drives"][0].update(unit_cost=0.,motor_continuous_torque_nm=0.)
    part=catalog["axes"][axes[0]]["drives"][0]
    del part["motor_continuous_torque_nm"]
    result=screen_catalog(sizing,catalog)["cycle_timing"]["cost_selection"]
    assert result["status"]=="unassessed" and result["axes"][axes[0]]["unassessed_drives"]==["unit"]
    part["available"]=False
    assert screen_catalog(sizing,catalog)["cycle_timing"]["cost_selection"]["status"]=="no_feasible_drive"
    for k,v in (("available",1),("unit_cost",-1.)):
        part["available"]=True
        part[k]=v
        with pytest.raises(ValueError):
            screen_catalog(sizing,catalog)


def test_fastest_cycle_under_budget_matches_explicit_combinations_and_deadline():
    import itertools
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={"cost_selection":{"currency":"USD","budget":0},"maximum_period_s":2.}
    for i,v in enumerate(catalog["axes"].values()):
        v["duty_cycle"]={"hold":{"duration_s":1.,"output_torque_nm":2.}}
        part=v["drives"][0]
        part.update(unit_cost=1.,motor_continuous_torque_nm=1. if i<2 else 2.)
        if i<2:
            v["drives"] += [dict(part,name="fast",unit_cost=2.,motor_continuous_torque_nm=2.),
                            dict(part,name="fast_tie",unit_cost=2.,motor_continuous_torque_nm=2.),
                            dict(part,name="unavailable",available=False,unit_cost=0.,motor_continuous_torque_nm=2.)]
    for budget in (5,6,7,8,9):
        catalog["cycle_timing"]["cost_selection"]["budget"]=budget
        study=screen_catalog(sizing,catalog)["cycle_timing"]["budget_timing"]
        sets=[(max(1.,max(4/p["motor_continuous_torque_nm"]**2 for p in combo)),sum(p["unit_cost"] for p in combo))
              for combo in itertools.product(*(v["drives"] for v in catalog["axes"].values()))
              if all(p.get("available",True) for p in combo) and sum(p["unit_cost"] for p in combo)<=budget]
        if not sets:
            assert study["status"]=="budget_insufficient" and study["minimum_budget_shortfall"]==1.
        else:
            period,cost=min(sets)
            assert study["fastest_period_s"]==period and study["minimum_cost_at_fastest_period"]==cost
            assert study["least_cost_combination_count"]==sets.count((period,cost))
            assert study["deadline_met"]==(period<=2.)
    # At budget 7 both axes can individually substitute a premium-1 part,
    # but only one such substitution fits the shared budget.
    catalog["cycle_timing"]["cost_selection"]["budget"]=7
    result=screen_catalog(sizing,catalog)["cycle_timing"]["budget_timing"]
    assert result["remaining_budget"]==1
    assert [result["alternative_premiums_by_axis"][a]["fast"] for a in axes[:2]]==[1.,1.]
    del catalog["cycle_timing"]["maximum_period_s"]
    assert screen_catalog(sizing,catalog)["cycle_timing"]["budget_timing"]["deadline_met"] is None


def test_budget_coverage_missing_prices_unknown_ratings_and_zero_budget():
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={"cost_selection":{"budget":0,"currency":"USD"}}
    for v in catalog["axes"].values():
        v["duty_cycle"]={"unloaded_dwell_s":1}
        v["drives"][0].update(unit_cost=0,motor_continuous_torque_nm=0)
    def study():
        return screen_catalog(sizing,catalog)["cycle_timing"]["budget_timing"]
    assert study()["status"]=="fastest" and study()["minimum_catalog_cost"]==0.
    v=catalog["axes"][axes[0]]
    v["drives"].append(dict(v["drives"][0],name="unknown",unit_cost=None))
    assert study()["status"]=="fastest_priced_assessed"
    v["drives"][0]["unit_cost"]=1.
    assert study()["status"]=="no_priced_set_within_budget"
    del v["drives"][0]["motor_continuous_torque_nm"]
    assert study()["status"]=="unassessed"
    assert study()["coverage_gaps"][axes[0]]==dict(feasible_drives_missing_cost=["unknown"],unassessed_drives=["unit"])


def test_cost_cycle_frontier_against_exhaustive_sets_and_tied_bottlenecks():
    import itertools
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={"maximum_period_s":3.,"cost_selection":{"currency":"USD","budget":7.,"pareto_frontier":True}}
    for i,v in enumerate(catalog["axes"].values()):
        v["duty_cycle"]={"hold":{"duration_s":1,"output_torque_nm":2.}}
        part=v["drives"][0]
        part.update(unit_cost=3. if i==0 else 1.,motor_continuous_torque_nm=2.)
        if i<2:
            v["drives"].append(dict(part,name="slow",unit_cost=1.,motor_continuous_torque_nm=1.))
    def study():
        return screen_catalog(sizing,catalog)["cycle_timing"]["cost_cycle_frontier"]
    combos=[(max(max(1.,4/p["motor_continuous_torque_nm"]**2) for p in c),sum(p["unit_cost"] for p in c))
            for c in itertools.product(*(v["drives"] for v in catalog["axes"].values()))]
    front=sorted({(t,c) for t,c in combos if not any(u<=t and d<=c and (u<t or d<c) for u,d in combos)})
    result=study()
    points=result["points"]
    assert [(p["period_s"],p["total_cost"]) for p in points]==front==[(1.,8.),(4.,6.)]
    assert [p["least_cost_combination_count"] for p in points]==[combos.count(k) for k in front]
    assert points[0]["deadline_met"] and not points[0]["within_budget"]
    assert points[1]["within_budget"] and not points[1]["deadline_met"]
    assert points[1]["limiting_axes"]==axes[:2] and points[1]["always_limiting_axes"]==axes[:1]
    assert points[1]["least_cost_drives_by_axis"][axes[1]]==["unit","slow"]
    catalog["cycle_timing"]={"cost_selection":{"currency":"USD","pareto_frontier":True}}
    assert study()["points"][0]["deadline_met"] is None and study()["points"][0]["within_budget"] is None
    catalog["axes"][axes[0]]["drives"][0]["unit_cost"]=None
    assert study()["status"]=="priced_assessed_only"
    for drive in catalog["axes"][axes[1]]["drives"]:
        drive["available"]=False
    assert study()["status"]=="no_feasible_set" and study()["points"]==[]


def test_frontier_bom_export_requires_tie_choices_and_protects_existing_files(tmp_path):
    from projects.manipulator.startup_drive_catalog import write_drive_bom
    axes,sizing,catalog=inputs()
    catalog["cycle_timing"]={"maximum_period_s":2.,"cost_selection":{"currency":"USD","budget":6,"pareto_frontier":True}}
    for i,v in enumerate(catalog["axes"].values()):
        v["duty_cycle"]={"hold":{"duration_s":1.,"output_torque_nm":1.}}
        part=v["drives"][0]
        part.update(unit_cost=1.,motor_continuous_torque_nm=1.)
        if i==2:
            v["drives"].append(dict(part,name="=special"))
    report=screen_catalog(sizing,catalog)
    path=tmp_path/"selected.csv"
    for choices in ({},{axes[2]:"wrong"},{"unknown":"=special"}):
        with pytest.raises(ValueError):
            write_drive_bom(path,report,catalog,1,choices)
        assert not path.exists()
    chosen={axes[2]:"=special"}
    write_drive_bom(path,report,catalog,1,chosen)
    data=path.read_bytes()
    assert b"\r" not in data
    with path.open() as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==6 and sum(float(row["unit_cost"]) for row in rows)==6.
    assert rows[2]["drive"]=="'=special" and all(row["cycle_rms_motor_torque_nm"]=="1.0" for row in rows)
    with pytest.raises(FileExistsError):
        write_drive_bom(path,report,catalog,1,chosen)
    assert path.read_bytes()==data
    catalog["axes"][axes[2]]["drives"][1]["available"]=False
    with pytest.raises(ValueError,match="no longer matches"):
        write_drive_bom(tmp_path/"stale.csv",report,catalog,1,chosen)
    catalog["cycle_timing"]["cost_selection"]["budget"]=5.
    report=screen_catalog(sizing,catalog)
    with pytest.raises(ValueError,match="deadline or budget"):
        write_drive_bom(tmp_path/"over.csv",report,catalog,1,{})
    assert not (tmp_path/"over.csv").exists()
