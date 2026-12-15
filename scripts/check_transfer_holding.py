"""Compare static drive margins at the stops and along the offset-grip transfer."""
import hashlib
import json
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity, read_bom


def shaft_screen(data, bending=False):
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    raw = (data/"offset-grip-transfer-shaft.json").read_bytes()
    load = dict(torque_nm=.4,shear_modulus_pa=80e9,max_shear_stress_pa=10e6,max_twist_rad=.00014)
    rows = []
    cases = json.loads(raw)
    if bending:
        cases.extend(study(data,shaft=True,bores=(11.4,11.6,11.8,11.9)))
        cases.sort(key=lambda c:c["dynamics"]["screw_shaft"]["inputs"]["inner_diameter_m"])
    for case in cases:
        shaft = case["dynamics"]["screw_shaft"]
        inputs = dict(shaft["inputs"],static_torsion=load)
        if bending:
            inputs["static_bending"] = dict(center_load_n=100,young_modulus_pa=200e9,
                                            max_stress_pa=15e6,max_deflection_m=20e-6)
        result = _shaft_mass_properties(inputs)
        if result["axial_inertia_kg_m2"]!=shaft["axial_inertia_kg_m2"]:
            raise ValueError("Shaft inertia differs from the timing control")
        torsion = result["static_torsion"]
        rows.append(dict(bore_mm=1000*shaft["inputs"]["inner_diameter_m"],ready_s=case["ready_s"],
                         command_n=case["command_n"],torsion=torsion,
                         combined_pass=case["status"]=="feasible" and torsion["passes"]))
        if bending:
            rows[-1]["bending"] = result["static_bending"]
            rows[-1]["combined_pass"] &= result["static_bending"]["passes"]
    return dict(timing_control_sha256=hashlib.sha256(raw).hexdigest(),rows=rows)


def support_study(data,shortfall=False,reserve=False):
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    raw = (data/"offset-grip-transfer-diameters.json").read_bytes()
    rows = []
    for case in json.loads(raw):
        if not case["combined_pass"]:
            continue
        inputs = case["inputs"]
        bending = inputs["static_bending"]
        if reserve:
            cases = [(1000,840,20e-6,nm*1e-9) for nm in (0,10,30,60)]
        elif shortfall:
            cases = [(1000,k,20e-6,None) for k in (798,839,840)]
        else:
            cases = [(k,h,20e-6,None) for k,h in ((500,500),(800,800),(900,900),(1000,1000),(1000,750))]+[
                (1,.5,100e-6,None),(.5,1,100e-6,None)]
        for left,right,limit,allowance in cases:
            bearings = dict(left_stiffness_n_m=left*1e6,right_stiffness_n_m=right*1e6,
                            left_max_reaction_n=60,right_max_reaction_n=60)
            if shortfall or reserve:
                bearings["right_stiffness_shortfall_fraction"] = .05
            spec = dict(bending,supports=bearings,max_deflection_m=limit,size_support_stiffness=True)
            if allowance is not None:
                spec["deflection_reserve_m"] = allowance
            shaft = _shaft_mass_properties(dict(inputs,static_bending=spec))
            limits = shaft["diameter_tolerance"]
            worst = max(limits["corners"].values(),key=lambda c:c["static_bending"]["peak_span_displacement"]["absolute_upper_bound_m"])
            rows.append(dict(bore_m=inputs["inner_diameter_m"],bending=worst["static_bending"],
                             command_n=case["command_n"],combined_pass=limits["structural_passes"]))
    return dict(control_sha256=hashlib.sha256(raw).hexdigest(),rows=rows)


def redesign_study(data):
    """Find the first structurally qualifying nominal OD on a 1 µm design grid."""
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    source = (data/"offset-grip-transfer-diameters.json").read_bytes()
    control, = [case for case in json.loads(source) if case["combined_pass"]]
    original = control["inputs"]
    supports = dict(left_stiffness_n_m=1e9,right_stiffness_n_m=840e6,right_stiffness_shortfall_fraction=.05,
                    left_max_reaction_n=60,right_max_reaction_n=60)
    bending = dict(original["static_bending"],supports=supports,deflection_reserve_m=60e-9)
    rows = []
    for od_um in range(18000,18051):
        inputs = dict(original,outer_diameter_m=od_um/1e6,outer_diameter_limits_m=[(od_um-20)/1e6,(od_um+20)/1e6],
                      static_bending=bending)
        result = _shaft_mass_properties(inputs)
        corners = result["diameter_tolerance"]["corners"]
        margins = {name:c["static_bending"]["support_stiffness_tolerance"]["deflection_margin_m"]
                   for name,c in corners.items()}
        witness = min(margins,key=margins.get)
        row = dict(nominal_od_um=od_um,nominal_mass_kg=result["mass_kg"],worst_corner=witness,
                   deflection_margin_m=margins[witness],structural_passes=result["diameter_tolerance"]["structural_passes"],
                   worst_shaft_inertia_kg_m2=max(c["axial_inertia_kg_m2"] for c in corners.values()))
        rows.append(row)
        if row["structural_passes"]:
            break
    selected = rows[-1] if rows[-1]["structural_passes"] else None
    return dict(control_sha256=hashlib.sha256(source).hexdigest(),baseline_inputs=dict(original,static_bending=bending),
                grid=dict(minimum_od_um=18000,maximum_od_um=18050,step_um=1,od_tolerance_um=20),
                scanned=rows,selected=selected,nominal_mass_increase_kg=
                selected["nominal_mass_kg"]-rows[0]["nominal_mass_kg"] if selected else None,
                redesigned_drive_timing_assessed=False)


def redesign_timing_study(data):
    """Replay the transfer command at all four shaft diameter corners for each stock."""
    from copy import deepcopy
    from projects.manipulator.drive_mount_gravity import _screw_free_approach

    redesign = redesign_study(data)
    source = (data/"offset-grip-transfer-shaft.json").read_bytes()
    records = json.loads(source)
    drive = deepcopy(records[0]["inputs"]["opposed_screw_drive"])
    motion = drive["free_approach"]
    components = motion["motor_dynamics"]["inertia_components"]
    control, = [r for r in json.loads((data/"offset-grip-transfer-diameters.json").read_bytes()) if r["combined_pass"]]
    command = control["command_n"]
    inertia_limit = control["inertia_limit_kg_m2"]
    cases = []
    for design in (redesign["scanned"][0],redesign["selected"]):
        nominal = design["nominal_od_um"]
        corners = []
        for outer in (nominal-20,nominal+20):
            for inner in redesign["baseline_inputs"]["inner_diameter_limits_m"]:
                components["screw_shaft"].update(outer_diameter_m=outer/1e6,inner_diameter_m=inner)
                approach = _screw_free_approach(drive,command)
                motor = approach["motor_dynamics"]
                buildup = approach["force_buildup"]
                bounded = buildup["worst_case"]
                inertia = motor["equivalent_inertia_kg_m2"]
                corners.append(dict(od_m=outer/1e6,id_m=inner,equivalent_inertia_kg_m2=inertia,
                    inertia_margin_kg_m2=inertia_limit-inertia,requested_acceleration_passes=motor["requested_acceleration_passes"],
                    effective_acceleration_rad_s2=motor["effective_acceleration_rad_s2"],
                    approach_s=approach["minimum_time_s"],approach_margin_s=approach["time_margin_s"],approach_passes=approach["passes"],
                    nominal_ready_s=buildup["minimum_ready_time_s"],nominal_ready_margin_s=buildup["time_margin_s"],
                    bounded_ready_s=bounded["minimum_ready_time_s"],bounded_ready_margin_s=bounded["time_margin_s"],
                    nominal_ready_passes=buildup["passes"],bounded_ready_passes=bounded["passes"]))
        timing_passes = all(c["approach_passes"] and c["bounded_ready_passes"] for c in corners)
        cases.append(dict(nominal_od_um=nominal,corners=corners,worst_ready_corner=min(corners,key=lambda c:c["bounded_ready_margin_s"]),
                          timing_passes=timing_passes,structural_passes=design["structural_passes"],
                          combined_pass=timing_passes and design["structural_passes"]))
    return dict(shaft_workflow_sha256=hashlib.sha256(source).hexdigest(),diameter_control_sha256=redesign["control_sha256"],
                command_n=command,inertia_limit_kg_m2=inertia_limit,baseline=cases[0],redesign=cases[1])


def delay_budget_study(data):
    """Hold the grasp command fixed while varying controller delay and ramp rate."""
    import math
    from projects.manipulator.drive_mount_gravity import _screw_free_approach, _timed_grid_selection

    timing = redesign_timing_study(data)
    archive = json.loads((data/"offset-grip-transfer-shaft.json").read_text())
    drive = archive[0]["inputs"]["opposed_screw_drive"]
    approach = drive["free_approach"]
    buildup = approach["force_buildup"]
    original_delay = buildup["controller_delay_s"]
    original_rate = buildup["mean_preload_ramp_n_s"]
    command = timing["command_n"]
    step = archive[0]["inputs"]["preload_step_n"]
    index = int(command/step)
    assert index*step == command
    fixed = dict(status="feasible",step_n=step,minimum_index=index,maximum_index=index,
                 recommended_index=index,specified_command_passes=True)
    shaft = approach["motor_dynamics"]["inertia_components"]["screw_shaft"]
    budgets = []
    trials = []
    for delay in (0,original_delay,.002010,.002100,.003):
        corners = []
        for row in timing["redesign"]["corners"]:
            shaft.update(outer_diameter_m=row["od_m"],inner_diameter_m=row["id_m"])
            buildup.update(controller_delay_s=delay,mean_preload_ramp_n_s=original_rate)
            motion = _screw_free_approach(drive,command)
            choice = _timed_grid_selection(fixed,drive,motion,True)
            evidence = dict(od_m=row["od_m"],id_m=row["id_m"])
            if delay == 0:
                limit = choice["additional_controller_delay"]["chosen"]["maximum_additional_delay_s"]
                for test_delay in (limit,math.nextafter(limit,math.inf)):
                    buildup["controller_delay_s"] = test_delay
                    verdict = _screw_free_approach(drive,command)["force_buildup"]["worst_case"]["passes"]
                    if verdict != (test_delay == limit):
                        raise ValueError("Controller delay boundary did not replay")
                budgets.append(dict(**evidence,maximum_controller_delay_s=limit))
                continue
            rate = choice["minimum_nominal_ramp_rate"]["mechanically_preferred"]["minimum_nominal_ramp_n_s"]
            current = motion["force_buildup"]["worst_case"]
            corners.append(dict(**evidence,minimum_nominal_ramp_n_s=rate,
                                original_rate_passes=current["passes"],original_rate_margin_s=current["time_margin_s"]))
        if corners:
            witness = max(corners,key=lambda row:row["minimum_nominal_ramp_n_s"])
            required = witness["minimum_nominal_ramp_n_s"]
            for row in corners:
                shaft.update(outer_diameter_m=row["od_m"],inner_diameter_m=row["id_m"])
                buildup["mean_preload_ramp_n_s"] = required
                replay = _screw_free_approach(drive,command)["force_buildup"]["worst_case"]
                row.update(replay_passes=replay["passes"],replay_margin_s=replay["time_margin_s"])
            trials.append(dict(controller_delay_s=delay,minimum_common_nominal_ramp_n_s=required,
                               original_rate_passes=all(c["original_rate_passes"] for c in corners),
                               common_rate_passes=all(c["replay_passes"] for c in corners),corners=corners))
    worst = min(budgets,key=lambda row:row["maximum_controller_delay_s"])
    return dict(command_n=command,ready_deadline_s=buildup["ready_deadline_s"],original_delay_s=original_delay,
                original_nominal_ramp_n_s=original_rate,shortfall_fraction=buildup["ramp_rate_shortfall_fraction"],
                governing_corner=worst,remaining_delay_s=worst["maximum_controller_delay_s"]-original_delay,
                delay_budgets=budgets,trials=trials)


def rate_grid_study(data, rate_cap_n_s=None, *, tick_period_us=None, arbitrary_phase=False, replay_cap=False):
    """Select a whole-N/s rate with 100 µs reserved at a 3 ms controller delay."""
    from fractions import Fraction
    import math
    from projects.manipulator.drive_mount_gravity import _screw_free_approach

    if rate_cap_n_s is not None and (not math.isfinite(rate_cap_n_s) or rate_cap_n_s<0):
        raise ValueError("The nominal ramp cap must be finite and nonnegative")
    if tick_period_us is not None and (type(tick_period_us) is not int or tick_period_us<=0):
        raise ValueError("Tick period must be a positive integer in microseconds")
    if arbitrary_phase and tick_period_us is None:
        raise ValueError("Arbitrary phase requires a tick period")
    period = Fraction(tick_period_us,1_000_000) if tick_period_us else None
    timing = redesign_timing_study(data)
    archive = json.loads((data/"offset-grip-transfer-shaft.json").read_text())
    drive = archive[0]["inputs"]["opposed_screw_drive"]
    approach = drive["free_approach"]
    buildup = approach["force_buildup"]
    deadline = Fraction(str(buildup["ready_deadline_s"]))
    reserve = Fraction(100,1_000_000)
    buildup["controller_delay_s"] = .003
    shaft = approach["motor_dynamics"]["inertia_components"]["screw_shaft"]
    def replay(rate):
        buildup["mean_preload_ramp_n_s"] = rate
        points = []
        for row in timing["redesign"]["corners"]:
            shaft.update(outer_diameter_m=row["od_m"],inner_diameter_m=row["id_m"])
            motion = _screw_free_approach(drive,timing["command_n"])
            ready = motion["force_buildup"]["worst_case"]["minimum_ready_time_s"]
            observed = Fraction(ready) if ready is not None else None
            tick_index = None
            if arbitrary_phase and observed is not None:
                observed += period
            elif period and observed is not None:
                tick_index = math.ceil(observed/period)
                observed = tick_index*period
            margin = deadline-observed if observed is not None else None
            points.append(dict(od_m=row["od_m"],id_m=row["id_m"],ready_s=ready,
                deadline_margin_s=float(margin) if margin is not None else None,
                passes=motion["passes"] and margin is not None and margin>=reserve))
            if arbitrary_phase:
                points[-1]["observed_ready_supremum_s"] = float(observed) if observed is not None else None
                if observed is not None and margin<reserve:
                    # Pick an attainable tick strictly after the reserved deadline and before the supremum.
                    completion = Fraction(ready)
                    tick = (max(completion,deadline-reserve)+observed)/2
                    phase = tick%period
                    points[-1]["failing_phase"] = dict(first_tick_offset_s=float(phase),
                        tick_index=int(tick//period),observed_ready_s=float(tick))
            elif period:
                points[-1].update(tick_index=tick_index,observed_ready_s=float(observed) if observed is not None else None)
        return dict(rate_n_s=rate,corners=points,passes=all(p["passes"] for p in points))
    # Bracket the fixed transfer study, then bisect the integer grid.
    high = math.ceil(buildup["mean_preload_ramp_n_s"])
    while not replay(high)["passes"]:
        high *= 2
        if high > 2**53:
            raise ValueError("No passing rate found in the exactly representable integer grid")
    low = 0
    while high-low>1:
        middle = (high+low)//2
        if replay(middle)["passes"]:
            high = middle
        else:
            low = middle
    result = dict(command_n=timing["command_n"],grid_step_n_s=1,controller_delay_s=buildup["controller_delay_s"],
                deadline_s=float(deadline),requested_reserve_s=float(reserve),rate_cap_n_s=rate_cap_n_s,
                selected_rate_n_s=high if rate_cap_n_s is None or high<=rate_cap_n_s else None,
                minimum_passing=replay(high),lower_neighbor=replay(low))
    if replay_cap:
        result["at_cap"] = replay(math.floor(rate_cap_n_s))
    if period:
        result["tick_period_us"] = tick_period_us
    return result


def jitter_study(data, rate_cap_n_s=None):
    """Perturb scheduled timestamps independently, allowing one consecutive missed update."""
    from fractions import Fraction
    import math

    cases = []
    period_us = 1000
    for jitter_us,misses in ((0,0),(50,0),(50,1)):
        gap_us = (misses+1)*period_us + 2*jitter_us
        case = rate_grid_study(data,rate_cap_n_s,tick_period_us=gap_us,arbitrary_phase=True)
        del case["tick_period_us"]
        case.update(nominal_period_us=period_us,timestamp_jitter_us=jitter_us,
                    max_consecutive_misses=misses,maximum_update_gap_us=gap_us)
        cutoff = Fraction(str(case["deadline_s"]))-Fraction(str(case["requested_reserve_s"]))
        for label in ("minimum_passing","lower_neighbor"):
            grid = case[label]
            worst = max(grid["corners"],key=lambda row:row["ready_s"])
            allowed = cutoff-Fraction(worst["ready_s"])
            bound = float(allowed)
            if Fraction(bound)>allowed:
                bound = math.nextafter(bound,-math.inf)
            grid.update(maximum_supported_gap_s=bound,governing_od_m=worst["od_m"],governing_id_m=worst["id_m"])
            for corner in grid["corners"]:
                witness = corner.pop("failing_phase",None)
                if witness:
                    # A single local gap suffices. First sample is early, next retained sample is late.
                    end = Fraction(witness["observed_ready_s"])
                    start = end-Fraction(gap_us,1_000_000)
                    corner["failing_gap"] = dict(previous_update_s=float(start),next_update_s=float(end))
        cases.append(case)
    return dict(model="Arbitrary phase, independent absolute timestamp errors around periodic scheduled ticks, final readiness sampling only.",
                cases=cases)


def period_budget_study(data, rate_cap_n_s=None):
    """Invert the bounded update-gap model for a whole-microsecond nominal period."""
    from fractions import Fraction

    cap = 1008 if rate_cap_n_s is None else rate_cap_n_s
    case = rate_grid_study(data,cap,replay_cap=True)
    grid = case["at_cap"]
    cutoff = Fraction(str(case["deadline_s"]))-Fraction(str(case["requested_reserve_s"]))
    rows = []
    for jitter_us,misses in ((0,0),(50,0),(50,1)):
        def assess(period):
            gap = Fraction((misses+1)*period + 2*jitter_us,1_000_000)
            corners = []
            for point in grid["corners"]:
                ready = point["ready_s"]
                margin = cutoff-Fraction(ready)-gap if ready is not None else None
                corners.append(dict(od_m=point["od_m"],id_m=point["id_m"],ready_s=ready,
                                    reserve_margin_s=float(margin) if margin is not None else None,
                                    passes=point["passes"] and margin is not None and margin>=0))
            return dict(period_us=period,maximum_gap_s=float(gap),corners=corners,passes=all(c["passes"] for c in corners))
        period = None
        if grid["passes"]:
            latest = max(Fraction(p["ready_s"]) for p in grid["corners"])
            upper = ((cutoff-latest)*1_000_000-2*jitter_us)//(misses+1)
            if upper>=1:
                period = upper
        rows.append(dict(timestamp_jitter_us=jitter_us,max_consecutive_misses=misses,maximum_period_us=period,
                         selected=assess(period) if period is not None else None,
                         next_period=assess(period+1 if period is not None else 1)))
    return dict(rate_cap_n_s=cap,modeled_rate_n_s=grid["rate_n_s"],command_n=case["command_n"],
                controller_delay_s=case["controller_delay_s"],deadline_s=case["deadline_s"],
                requested_reserve_s=case["requested_reserve_s"],cases=rows)


def command_window_study(data, *, stock=None):
    """Replay each mechanically allowed preload against the reserved observation deadline."""
    from fractions import Fraction
    from projects.manipulator.drive_mount_gravity import _screw_free_approach

    shaft_inputs = json.loads((data/"offset-grip-transfer-shaft.json").read_text())[0]["inputs"]
    drive = shaft_inputs["opposed_screw_drive"]
    mechanical = dict(shaft_inputs,opposed_screw_drive={k:v for k,v in drive.items() if k!="free_approach"})
    source = (data/"offset-grip-transfer-screw.json").read_bytes()
    control, = (row for row in json.loads(source) if row["inputs"]==mechanical)
    grid = control["command_tracking"]["command_grid"]
    commands = [i*grid["step_n"] for i in range(grid["minimum_index"],grid["maximum_index"]+1)]
    motion = drive["free_approach"]
    buildup = motion["force_buildup"]
    buildup["controller_delay_s"] = .003
    cutoff = Fraction(str(buildup["ready_deadline_s"]))-Fraction(100,1_000_000)
    shaft = motion["motor_dynamics"]["inertia_components"]["screw_shaft"]
    if stock is None:
        points = redesign_timing_study(data)["redesign"]["corners"]
    else:
        points = [dict(od_m=o,id_m=i) for o in stock["outer_diameter_limits_m"] for i in stock["inner_diameter_limits_m"]]
    cases = []
    for rate,period_us,skips in ((1008,545,1),(1008,546,1),(1012,1000,1),(1070,1000,1)):
        jitter_us = 50
        gap = Fraction((1+skips)*period_us+2*jitter_us,1_000_000)
        buildup["mean_preload_ramp_n_s"] = rate
        commands_checked = []
        for command in commands:
            corners = []
            for point in points:
                shaft.update(outer_diameter_m=point["od_m"],inner_diameter_m=point["id_m"])
                approach = _screw_free_approach(drive,command)
                ready = approach["force_buildup"]["worst_case"]["minimum_ready_time_s"]
                margin = cutoff-Fraction(ready)-gap
                corners.append(dict(od_m=point["od_m"],id_m=point["id_m"],ready_s=ready,
                                    reserved_margin_s=float(margin),passes=approach["passes"] and margin>=0))
            worst = min(corners,key=lambda c:c["reserved_margin_s"])
            commands_checked.append(dict(command_n=command,corners=corners,worst_corner=worst,
                                         passes=all(c["passes"] for c in corners)))
        cases.append(dict(nominal_rate_n_s=rate,period_us=period_us,jitter_us=jitter_us,maximum_skips=skips,
                          maximum_gap_s=float(gap),commands_checked=commands_checked,
                          feasible_commands_n=[r["command_n"] for r in commands_checked if r["passes"]]))
    return dict(mechanical_sha256=hashlib.sha256(source).hexdigest(),mechanical_grid=grid,
                allowed_mechanical_commands_n=commands,tracking_tolerance_n=mechanical["preload_tolerance_n"],
                lower_mechanical_witness=control["lower_witness"],upper_mechanical_witness=control["upper_witness"],
                deadline_s=buildup["ready_deadline_s"],reserve_s=.0001,controller_delay_s=buildup["controller_delay_s"],
                cases=cases)


def command_structure_study(data):
    """Apply closing torque at preload tracking endpoints to the selected stock."""
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_inputs, _shaft_mass_properties

    window = command_window_study(data)
    design = redesign_study(data)
    raw = json.loads((data/"offset-grip-transfer-shaft.json").read_text())[0]["inputs"]
    drive = {k:v for k,v in raw["opposed_screw_drive"].items() if k!="free_approach"}
    stock = dict(design["baseline_inputs"])
    nominal_um = design["selected"]["nominal_od_um"]
    tolerance_um = design["grid"]["od_tolerance_um"]
    stock.update(outer_diameter_m=nominal_um/1e6,
                 outer_diameter_limits_m=[(nominal_um+d)/1e6 for d in (-tolerance_um,tolerance_um)])
    commands = []
    error = window["tracking_tolerance_n"]
    for command in window["allowed_mechanical_commands_n"]:
        loads = []
        for actual in (command-error,command+error):
            inputs = dict(raw,opposed_screw_drive=drive,preload_per_jaw_n=actual)
            closing = _parallel_jaw_inputs(inputs)[-1][1]
            motor_nm = closing["required_motor_closing_torque_nm"]
            shaft_nm = motor_nm*drive["motor_to_screw_ratio"]
            torsion = dict(stock["static_torsion"],torque_nm=shaft_nm)
            result = _shaft_mass_properties(dict(stock,static_torsion=torsion))["diameter_tolerance"]
            corners = []
            for name,point in result["corners"].items():
                bend = point["static_bending"]
                twist = point["static_torsion"]
                support = bend["support_stiffness_tolerance"]
                corners.append(dict(corner=name,shear_pa=twist["peak_shear_stress_pa"],twist_rad=twist["signed_twist_rad"],
                                    twist_margin_rad=twist["twist_margin_rad"],combined_stress_pa=bend["governing_stress_pa"],
                                    stress_margin_pa=bend["stress_margin_pa"],deflection_margin_m=support["deflection_margin_m"],
                                    passes=point["structural_passes"]))
            loads.append(dict(actual_preload_n=actual,motor_torque_nm=motor_nm,shaft_torque_nm=shaft_nm,
                              motor_passes=closing["passes"],structure_passes=result["structural_passes"],corners=corners))
        commands.append(dict(command_n=command,tracking_endpoints=loads,
                             passes=all(r["structure_passes"] and r["motor_passes"] for r in loads)))
    qualified = {c["command_n"] for c in commands if c["passes"]}
    cases = [dict(nominal_rate_n_s=c["nominal_rate_n_s"],period_us=c["period_us"],
                  timing_commands_n=c["feasible_commands_n"],
                  combined_commands_n=[n for n in c["feasible_commands_n"] if n in qualified]) for c in window["cases"]]
    return dict(stock_inputs=stock,archived_reference_torque_nm=stock["static_torsion"]["torque_nm"],
                screw_inputs=drive,tracking_tolerance_n=error,commands=commands,cases=cases)


def transverse_study(data):
    """Bracket the permissible nonnegative transverse load on a 1 µN grid."""
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    structure = command_structure_study(data)
    stock = structure["stock_inputs"]
    commands = []
    for command in structure["commands"]:
        def replay(micronewtons):
            force = micronewtons/1e6
            rows = []
            for endpoint in command["tracking_endpoints"]:
                torsion = dict(stock["static_torsion"],torque_nm=endpoint["shaft_torque_nm"])
                bending = dict(stock["static_bending"],center_load_n=force)
                result = _shaft_mass_properties(dict(stock,static_torsion=torsion,static_bending=bending))
                for name,c in result["diameter_tolerance"]["corners"].items():
                    b = c["static_bending"]
                    checks = dict(shaft_shear=c["static_torsion"]["shear_passes"],shaft_twist=c["static_torsion"]["twist_passes"],
                                  combined_midspan_stress=b["stress_passes"],nominal_span_displacement=b["deflection_passes"],
                                  minimum_support_stiffness_span_displacement=b["support_stiffness_tolerance"]["passes"])
                    checks.update({side+"_reaction":v["passes"] for side,v in b["supports"].items()})
                    rows.append(dict(actual_preload_n=endpoint["actual_preload_n"],corner=name,
                                     deflection_margin_m=b["support_stiffness_tolerance"]["deflection_margin_m"],
                                     failed_criteria=[k for k,ok in checks.items() if not ok],passes=c["structural_passes"]))
            return dict(load_n=force,passes=all(r["passes"] for r in rows),corners_by_preload=rows)
        # Each support carries half the center load, so this upper bracket necessarily fails.
        caps = stock["static_bending"]["supports"]
        low,high = 0,int(2*min(caps["left_max_reaction_n"],caps["right_max_reaction_n"])*1e6)+1
        if not replay(low)["passes"] or replay(high)["passes"]:
            raise ValueError("Transfer load capacity does not have the expected passing and failing brackets")
        while high-low>1:
            mid = (high+low)//2
            if replay(mid)["passes"]:
                low = mid
            else:
                high = mid
        commands.append(dict(command_n=command["command_n"],maximum_passing=replay(low),first_failing=replay(high)))
    return dict(load_grid_step_n=1e-6,nominal_od_m=stock["outer_diameter_m"],
                tracking_tolerance_n=structure["tracking_tolerance_n"],commands=commands)


def _overload_stock(source, original, bending, tolerance_um, od_um):
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    stock = dict(original,static_bending=bending,outer_diameter_m=od_um/1e6,
                 outer_diameter_limits_m=[(od_um+d)/1e6 for d in (-tolerance_um,tolerance_um)])
    loads = []
    for command in source["commands"]:
        for endpoint in command["tracking_endpoints"]:
            spec = dict(stock,static_torsion=dict(stock["static_torsion"],torque_nm=endpoint["shaft_torque_nm"]))
            result = _shaft_mass_properties(spec)
            corners = result["diameter_tolerance"]["corners"]
            margins = {name:v["static_bending"]["support_stiffness_tolerance"]["deflection_margin_m"]
                       for name,v in corners.items()}
            loads.append(dict(command_n=command["command_n"],actual_preload_n=endpoint["actual_preload_n"],
                              worst_deflection_margin_m=min(margins.values()),worst_corner=min(margins,key=margins.get),
                              passes=result["diameter_tolerance"]["structural_passes"] and endpoint["motor_passes"]))
    return dict(nominal_od_um=od_um,stock_inputs=stock,nominal_mass_kg=result["mass_kg"],
                load_cases=loads,passes=all(r["passes"] for r in loads))


def overload_study(data):
    """Resize the annulus for a 105 N midspan point load, then replay the stock timing."""

    source = command_structure_study(data)
    original = source["stock_inputs"]
    bending = dict(original["static_bending"],center_load_n=105)
    tolerance_um = round((original["outer_diameter_limits_m"][1]-original["outer_diameter_m"])*1e6)
    def evaluate(od_um):
        return _overload_stock(source,original,bending,tolerance_um,od_um)
    lo = round(original["outer_diameter_m"]*1e6)
    hi = 19000
    baseline = evaluate(lo)
    if baseline["passes"] or not evaluate(hi)["passes"]:
        raise ValueError("105 N study lacks expected failing and passing structural brackets")
    # All section stiffness and strength margins increase with OD for the prescribed loads.
    while hi-lo>1:
        mid = (lo+hi)//2
        if evaluate(mid)["passes"]:
            hi = mid
        else:
            lo = mid
    selected = evaluate(hi)
    timing = command_window_study(data,stock=selected["stock_inputs"])
    return dict(search_grid_um=[baseline["nominal_od_um"],19000,1],center_load_n=105,baseline=baseline,
                lower_neighbor=evaluate(lo),selected=selected,
                nominal_mass_penalty_kg=selected["nominal_mass_kg"]-baseline["nominal_mass_kg"],
                timing=timing["cases"])


def lightweight_study(data, *, nominal_bores_um=None):
    """Compare the first passing OD at each illustrative bore on a bounded design grid."""
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    source = command_structure_study(data)
    base = source["stock_inputs"]
    bending = dict(base["static_bending"],center_load_n=105)
    rows = []
    bores = list(range(11700,15701,500)) if nominal_bores_um is None else list(nominal_bores_um)
    for bore in bores:
        original = dict(base,inner_diameter_m=bore/1e6,inner_diameter_limits_m=[(bore+d)/1e6 for d in (-100,100)])
        def evaluate(od):
            return _overload_stock(source,original,bending,20,od)
        low,high = 18011,20500
        if not evaluate(high)["passes"]:
            rows.append(dict(bore_um=bore,status="no_structural_stock"))
            continue
        while high-low>1:
            mid = (low+high)//2
            if evaluate(mid)["passes"]:
                high = mid
            else:
                low = mid
        model = evaluate(high)
        stock = model["stock_inputs"]
        inertia_corner = dict(stock,outer_diameter_m=stock["outer_diameter_limits_m"][1],
                              inner_diameter_m=stock["inner_diameter_limits_m"][0])
        inertia_corner.pop("outer_diameter_limits_m")
        inertia_corner.pop("inner_diameter_limits_m")
        inertia = _shaft_mass_properties(inertia_corner)["axial_inertia_kg_m2"]
        window = command_window_study(data,stock=stock)
        timing, = [c for c in window["cases"] if c["nominal_rate_n_s"]==1070]
        rows.append(dict(bore_um=bore,minimum_structural_od_um=high,
                         previous_od_fails=not evaluate(low)["passes"] if low>=18012 else None,
                         nominal_mass_kg=model["nominal_mass_kg"],worst_shaft_inertia_kg_m2=inertia,
                         worst_reserved_margin_s=min(r["worst_corner"]["reserved_margin_s"] for r in timing["commands_checked"]),
                         feasible_commands_n=timing["feasible_commands_n"],
                         status="qualified" if timing["feasible_commands_n"]==window["allowed_mechanical_commands_n"] else "timing_failed"))
    eligible = [r for r in rows if r["status"]=="qualified"]
    # Larger OD at the same bore increases both objectives and slows the capped approach.
    frontier = [r for r in eligible if not any(
        q["nominal_mass_kg"]<=r["nominal_mass_kg"] and q["worst_shaft_inertia_kg_m2"]<=r["worst_shaft_inertia_kg_m2"]
        and (q["nominal_mass_kg"]<r["nominal_mass_kg"] or q["worst_shaft_inertia_kg_m2"]<r["worst_shaft_inertia_kg_m2"])
        for q in eligible)]
    return dict(center_load_n=105,nominal_od_grid_um=[18012,20500,1],nominal_bores_um=bores,outer_tolerance_um=20,
                inner_tolerance_um=100,nominal_rate_n_s=1070,period_us=1000,jitter_us=50,maximum_skips=1,
                rows=rows,pareto_bores_um=[r["bore_um"] for r in frontier],
                minimum_mass_bore_um=min(eligible,key=lambda r:r["nominal_mass_kg"])["bore_um"] if eligible else None,
                minimum_inertia_bore_um=min(eligible,key=lambda r:r["worst_shaft_inertia_kg_m2"])["bore_um"] if eligible else None)


def envelope_fit_study(data, housing_id_um=19600, insert_od_um=13800,
                       housing_radial_clearance_um=100, passage_radial_clearance_um=100, *, stock_study=None):
    """Filter the 105 N shaft grid against supplied worst-case concentric diameters."""
    spec = dict(housing_id_um=housing_id_um,insert_od_um=insert_od_um,
                housing_radial_clearance_um=housing_radial_clearance_um,passage_radial_clearance_um=passage_radial_clearance_um)
    if any(type(value) is not int or value<0 for value in spec.values()) or not housing_id_um:
        raise ValueError("Supply a positive housing diameter and nonnegative insert diameter and clearances in whole µm")
    study = lightweight_study(data) if stock_study is None else stock_study
    rows = []
    for candidate in study["rows"]:
        if candidate["status"]!="qualified":
            continue
        od = candidate["minimum_structural_od_um"]+study["outer_tolerance_um"]
        bore = candidate["bore_um"]-study["inner_tolerance_um"]
        housing = (housing_id_um-od)/2-housing_radial_clearance_um
        passage = (bore-insert_od_um)/2-passage_radial_clearance_um
        margins = dict(housing=housing,passage=passage)
        rows.append(dict(**candidate,maximum_od_um=od,minimum_bore_um=bore,radial_margin_um=margins,
                         limiting_clearances=[name for name,value in margins.items() if value==min(margins.values())],
                         fits=min(margins.values())>=0))
    passing = [r for r in rows if r["fits"]]
    return dict(envelope=spec,qualified_stock=rows,selected=min(passing,key=lambda r:r["nominal_mass_kg"]) if passing else None)


def _maximum_span_angle(replay):
    """Locate the last passing binary64 milliradian input in the modeled tilt domain."""
    import math
    import struct
    upper = math.nextafter(math.pi*500,0.)
    if replay(0.)<0:
        return None
    if replay(upper)>=0:
        return upper
    low = 0
    high = int.from_bytes(struct.pack(">d",upper),"big")
    while high-low>1:
        middle = (low+high)//2
        angle = struct.unpack(">d",middle.to_bytes(8,"big"))[0]
        if replay(angle)>=0:
            low = middle
        else:
            high = middle
    return struct.unpack(">d",low.to_bytes(8,"big"))[0]


def _installation_capacity(constraints):
    """Intersect nonnegative budget - multiplier * setting >= 0 constraints."""
    import math
    from fractions import Fraction

    impossible = [name for name,budget,_ in constraints if budget<0]
    if impossible:
        return dict(status="infeasible_at_zero",maximum=None,governing=impossible)
    bounds = [(budget/multiplier,name) for name,budget,multiplier in constraints if multiplier>0]
    if not bounds:
        return dict(status="unbounded",maximum=None,governing=[])
    exact = min(bound for bound,_ in bounds)
    from sys import float_info
    value = float(min(exact,Fraction(float_info.max)))
    if Fraction(value)>exact:
        value = math.nextafter(value,0.)
    following = math.nextafter(value,math.inf)
    def least_margin(at):
        return min(budget-multiplier*Fraction(at) for _,budget,multiplier in constraints)
    return dict(status="bounded",maximum=value,governing=[name for bound,name in bounds if bound==exact],
                boundary_margin_um=float(least_margin(value)),next_value=following if math.isfinite(following) else None,
                next_margin_um=float(least_margin(following)) if math.isfinite(following) else None)


def offset_fit_study(data, housing_offset_um=40, passage_offset_um=20, *, span_angles=None, runout_um=None, **envelope):
    """Apply stationary-interface offset budgets and same-stock full-span shaft motion."""
    from fractions import Fraction
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    import math
    from projects.manipulator.drive_mount_gravity import _span_displacement

    if span_angles and any(type(a) not in (int,float) or not math.isfinite(a) or a<0 or a>=math.pi*500
                           for a in span_angles.values()):
        raise ValueError("Span tilt angles must be finite and nonnegative below 90 degrees")
    if runout_um is not None and (runout_um.keys()!={"housing","passage"} or
            any(type(a) not in (float,int) or not math.isfinite(a) or a<0 for a in runout_um.values())):
        raise ValueError("Supply finite nonnegative OD and bore radial eccentricity amplitudes in µm")
    offsets = dict(housing=housing_offset_um,passage=passage_offset_um)
    if any(type(x) is not int or x<0 for x in offsets.values()):
        raise ValueError("Center offsets must be nonnegative whole µm")
    reference = envelope_fit_study(data,**envelope)
    spec = reference["envelope"]
    stock = redesign_study(data)["baseline_inputs"]
    bending = dict(stock["static_bending"],center_load_n=105)
    rows = []
    for candidate in reference["qualified_stock"]:
        od,bore = candidate["minimum_structural_od_um"],candidate["bore_um"]
        model = dict(stock,outer_diameter_m=od/1e6,inner_diameter_m=bore/1e6,static_bending=bending,
                     outer_diameter_limits_m=[(od+d)/1e6 for d in (-20,20)],
                     inner_diameter_limits_m=[(bore+d)/1e6 for d in (-100,100)])
        corners = _shaft_mass_properties(model)["diameter_tolerance"]["corners"]
        witnesses = {}
        separate_margins = []
        limits = {"housing":[],"passage":[]}
        scale_rows = []
        amplitude_rows = {"housing":[],"passage":[]}
        for name,corner in corners.items():
            section = corner["inputs"]
            actual_od = round(section["outer_diameter_m"]*1e6)
            actual_bore = round(section["inner_diameter_m"]*1e6)
            peak = corner["static_bending"]["support_stiffness_tolerance"]["peak_span_displacement"]
            displacement = Fraction(peak["absolute_upper_bound_m"])*1_000_000
            original = dict(housing=Fraction(spec["housing_id_um"]-actual_od,2)-spec["housing_radial_clearance_um"],
                            passage=Fraction(actual_bore-spec["insert_od_um"],2)-spec["passage_radial_clearance_um"])
            for interface,raw in original.items():
                if runout_um is not None:
                    raw -= Fraction(runout_um[interface])
                margin = raw-offsets[interface]-displacement
                evidence = {}
                if span_angles:
                    span = Fraction(stock["length_m"])
                    supports = bending["supports"]
                    left = Fraction(105)/(2*Fraction(supports["left_stiffness_n_m"]))
                    right = Fraction(105)/(2*Fraction(supports["right_stiffness_n_m"])*(1-Fraction(supports["right_stiffness_shortfall_fraction"])))
                    beam = Fraction(math.nextafter(corner["static_bending"]["signed_beam_deflection_m"],math.inf))
                    def replay(angle):
                        theta = angle/1000
                        drift = span*Fraction(math.nextafter(math.tan(theta),math.inf) if theta else 0)
                        radius_loss = (spec["insert_od_um"]*math.sin(theta/2)**2/math.cos(theta) if interface=="passage" else 0)
                        projection = Fraction(math.nextafter(radius_loss,math.inf) if radius_loss else 0)
                        allowed = raw-offsets[interface]-projection
                        peak_at = _span_displacement(left,right+drift,beam,span,allowed/1_000_000)
                        joint_loss = Fraction(peak_at["absolute_upper_bound_m"])*1_000_000
                        return (allowed-joint_loss,allowed-displacement-drift*1_000_000,
                                dict(peak_position_from_left_m=peak_at["position_from_left_m"],
                                     combined_displacement_um=float(joint_loss),projected_radius_increment_um=float(projection)))
                    margin,separate,evidence = replay(span_angles[interface])
                    separate_margins.append(separate)
                    maximum = _maximum_span_angle(lambda a:replay(a)[0])
                    previous = _maximum_span_angle(lambda a:replay(a)[1])
                    boundary = maximum if maximum is not None else 0.
                    at,_,where = replay(boundary)
                    following = math.nextafter(boundary,math.inf)
                    next_margin = replay(following)[0] if maximum is not None and following<math.pi*500 else None
                    limits[interface].append(dict(corner=name,maximum_mrad=maximum,separate_maximum_mrad=previous,
                        boundary_margin_um=float(at),boundary_position_m=where["peak_position_from_left_m"],
                        next_angle_mrad=following if next_margin is not None else None,
                        next_margin_um=float(next_margin) if next_margin is not None else None))
                if runout_um is not None:
                    amplitude = Fraction(runout_um[interface])
                    demand = offsets[interface]+amplitude
                    amplitude_rows[interface].append((name,margin+amplitude,Fraction(1)))
                    scale_rows.append((interface+"/"+name,margin+demand,demand))
                if interface not in witnesses or margin<witnesses[interface][0]:
                    witnesses[interface] = (margin,dict(corner=name,actual_od_um=actual_od,actual_bore_um=actual_bore,
                        displacement_bound_um=float(displacement),permitted_center_offset_um=float(margin+offsets[interface]),
                        remaining_radial_margin_um=float(margin),passes=margin>=0,**evidence))
        controlling = min(v[0] for v in witnesses.values())
        rows.append(dict(bore_um=bore,nominal_od_um=od,nominal_mass_kg=candidate["nominal_mass_kg"],
                         interfaces={k:v[1] for k,v in witnesses.items()},
                         limiting_interfaces=[k for k,v in witnesses.items() if v[0]==controlling],fits=controlling>=0))
        if runout_um is not None:
            rows[-1]["installation_capacity"] = dict(
                radial_amplitude_um={side:_installation_capacity(checks) for side,checks in amplitude_rows.items()},
                common_offset_and_amplitude_scale=_installation_capacity(scale_rows))
        if span_angles:
            rows[-1]["separate_extrema_margin_um"] = float(min(separate_margins))
            for side,cases in limits.items():
                governing = min(cases,key=lambda c:-1 if c["maximum_mrad"] is None else c["maximum_mrad"])
                separate = [c["separate_maximum_mrad"] for c in cases]
                rows[-1]["interfaces"][side]["angle_capacity"] = dict(governing,
                    governing_corners=[c["corner"] for c in cases if c["maximum_mrad"]==governing["maximum_mrad"]],
                    separate_maximum_mrad=None if None in separate else min(separate),corner_limits=cases)
    passing = [r for r in rows if r["fits"]]
    return dict(envelope=spec,center_offsets_um=offsets,transverse_load_n=105,
                concentric_selected_bore_um=reference["selected"]["bore_um"] if reference["selected"] else None,
                candidates=rows,selected=min(passing,key=lambda r:r["nominal_mass_kg"]) if passing else None)


def angle_fit_study(data, housing_angle_mrad=.1, passage_angle_mrad=.05, **fit_inputs):
    """Bound mating-axis tilt from the unloaded shaft's left support datum."""
    import math

    angles = dict(housing=housing_angle_mrad,passage=passage_angle_mrad)
    if any(type(a) not in (float,int) or not math.isfinite(a) or a<0 or a>=math.pi*500 for a in angles.values()):
        raise ValueError("Supply finite nonnegative angular bounds below 90 degrees in mrad")
    base = offset_fit_study(data,**fit_inputs)
    stock = redesign_study(data)["baseline_inputs"]
    span_um = stock["length_m"]*1e6
    radius_um = base["envelope"]["insert_od_um"]/2
    rows = []
    for candidate in base["candidates"]:
        interfaces = {}
        for name,w in candidate["interfaces"].items():
            def loss(mrad):
                theta = mrad/1000
                # sec(theta)-1 in a cancellation-resistant form.
                extra = radius_um*2*math.sin(theta/2)**2/math.cos(theta) if name=="passage" else 0
                return span_um*math.tan(theta)+extra
            budget = w["remaining_radial_margin_um"]
            maximum = None
            if budget>=0:
                lo,hi = 0.,math.pi*500
                for _ in range(80):
                    mid = (lo+hi)/2
                    if loss(mid)<=budget:
                        lo = mid
                    else:
                        hi = mid
                maximum = lo
            demand = loss(angles[name])
            interfaces[name] = dict(**w,angular_loss_um=demand,maximum_supported_angle_mrad=maximum,
                                    final_margin_um=budget-demand,angle_passes=demand<=budget)
        least = min(w["final_margin_um"] for w in interfaces.values())
        rows.append(dict(nominal_od_um=candidate["nominal_od_um"],bore_um=candidate["bore_um"],
                         nominal_mass_kg=candidate["nominal_mass_kg"],interfaces=interfaces,
                         limiting_interfaces=[k for k,w in interfaces.items() if w["final_margin_um"]==least],fits=least>=0))
    eligible = [row for row in rows if row["fits"]]
    return dict(span_m=stock["length_m"],datum="Left support plane of the unloaded shaft",envelope=base["envelope"],
                center_offsets_um=base["center_offsets_um"],angles_mrad=angles,candidates=rows,
                selected=min(eligible,key=lambda r:r["nominal_mass_kg"]) if eligible else None)


def robust_fit_study(data):
    """Rank structurally sized sections in the local bore grid at three mounting tolerances."""
    sections = lightweight_study(data,nominal_bores_um=range(14200,14701,50))
    fit = offset_fit_study(data,stock_study=sections,span_angles={"housing":.1,"passage":.053},
                           runout_um={"housing":10,"passage":4})
    catalog = {r["bore_um"]:r for r in sections["rows"]}
    candidates = []
    for row in fit["candidates"]:
        section = catalog[row["bore_um"]]
        capacity = row["installation_capacity"]["common_offset_and_amplitude_scale"]
        candidates.append(dict(bore_um=row["bore_um"],nominal_od_um=row["nominal_od_um"],
                               nominal_mass_kg=row["nominal_mass_kg"],previous_od_fails=section["previous_od_fails"],
                               timing_commands_n=section["feasible_commands_n"],timing_margin_s=section["worst_reserved_margin_s"],
                               scale_capacity=capacity,baseline_governing_corners={k:v["corner"] for k,v in row["interfaces"].items()}))
    scenarios = []
    for scale in (1.,1.1,1.25):
        passing = [r for r in candidates if r["scale_capacity"]["status"]=="unbounded" or
                   (r["scale_capacity"]["status"]=="bounded" and r["scale_capacity"]["maximum"]>=scale)]
        choice = min(passing,key=lambda r:r["nominal_mass_kg"]) if passing else None
        scenarios.append(dict(required_scale=scale,passing_bores_um=[r["bore_um"] for r in passing],selected=choice))
    return dict(nominal_bore_grid_um=[14200,14700,50],nominal_od_grid_um=sections["nominal_od_grid_um"],
                transverse_load_n=105,baseline_center_offsets_um=fit["center_offsets_um"],
                baseline_radial_amplitudes_um={"housing":10,"passage":4},angles_mrad={"housing":.1,"passage":.053},
                installation_envelope=fit["envelope"],candidates=candidates,scenarios=scenarios)


def bore_limits(data,outer_um=0):
    rows = []
    for case in study(data,shaft=True,bores=(11.5,11.6,11.7,11.8,11.9),tolerance_um=100,outer_um=outer_um):
        shaft = case["dynamics"]["screw_shaft"]
        limits = shaft["diameter_tolerance" if outer_um else "bore_tolerance"]
        points = limits["corners" if outer_um else "endpoints"].values()
        target = case["bounded_torque"]["weakest_mechanical"]
        capacities = target["diameter_corner_inertia_capacity" if outer_um else "bore_endpoint_inertia_capacity"]
        timing = all(r["specified_inertia_passes"] for r in capacities.values())
        rows.append(dict(inputs=shaft["inputs"],command_n=target["command_n"],
                         inertia_limit_kg_m2=target["inertia_capacity"]["maximum_equivalent_inertia_kg_m2"],
                         worst_inertia_kg_m2=max(p["equivalent_inertia_kg_m2"] for p in points),
                         worst_deflection_m=max(abs(p["static_bending"]["signed_center_deflection_m"]) for p in points),
                         timing_passes=timing,structural_passes=limits["structural_passes"],
                         combined_pass=timing and limits["structural_passes"]))
    return rows


def study(data, *, robust_fit=False, runout=False, od_runout_um=None, bore_runout_um=None, span_fit=False, angle_fit=False, housing_angle_mrad=None, passage_angle_mrad=None, offset_fit=False, housing_offset_um=None, passage_offset_um=None, envelope_fit=False, housing_id_um=None, insert_od_um=None, housing_radial_clearance_um=None, passage_radial_clearance_um=None, lightweight=False, overload=False, transverse=False, command_structure=False, command_window=False, period_budget=False, jitter=False, phase=False, ticks=False, rate_grid=False, rate_cap_n_s=None, delay_budget=False, redesign_timing=False, redesign=False, reserve=False, shortfall=False, supports=False, diameters=False, outer_um=0, tolerance=False, tolerance_um=0, bores=(0,8,11,12,14), bending=False, torsion=False, placement=False, capacity=False, acceleration=False, timed=False, speed=False, rotor=False, envelopes=False, rms=False, cycle=False, release=False, pickup=False, grasp=False, contacts=False, pads=False, pressure=False, preload_range=False, tracking=False, grid=False, jaw_limit=False, screw=False, approach=False, ready=False, select=False, uncertainty=False, dynamics=False, components=False, shaft=False):
    envelope = dict(housing_id_um=housing_id_um,insert_od_um=insert_od_um,
                    housing_radial_clearance_um=housing_radial_clearance_um,passage_radial_clearance_um=passage_radial_clearance_um)
    envelope = {name:value for name,value in envelope.items() if value is not None}
    offsets = {k:v for k,v in dict(housing_offset_um=housing_offset_um,passage_offset_um=passage_offset_um).items() if v is not None}
    angles = {k:v for k,v in dict(housing_angle_mrad=housing_angle_mrad,passage_angle_mrad=passage_angle_mrad).items() if v is not None}
    with_runout = runout or od_runout_um is not None or bore_runout_um is not None
    if with_runout and not (runout or span_fit):
        raise ValueError("Runout inputs require --runout or --span-fit")
    if robust_fit:
        if angles or offsets or envelope or with_runout or rate_cap_n_s is not None:
            raise ValueError("--robust-fit uses the documented transfer and installation cases")
        return robust_fit_study(data)
    if span_fit or runout:
        if rate_cap_n_s is not None:
            raise ValueError("--span-fit uses the documented 1070 N/s ramp")
        tilts = dict(housing=angles.get("housing_angle_mrad",.1),passage=angles.get("passage_angle_mrad",.053))
        amplitudes = None
        if with_runout:
            amplitudes = dict(housing=(10 if runout else 0) if od_runout_um is None else od_runout_um,
                              passage=(4 if runout else 0) if bore_runout_um is None else bore_runout_um)
        output = offset_fit_study(data,span_angles=tilts,runout_um=amplitudes,**offsets,**envelope)
        if amplitudes is not None:
            output["radial_eccentricity_amplitudes_um"] = amplitudes
        output.update(angles_mrad=tilts,datum="Left support plane of the unloaded shaft")
        return output
    if angle_fit:
        if rate_cap_n_s is not None:
            raise ValueError("--angle-fit uses the documented 1070 N/s ramp")
        return angle_fit_study(data,**angles,**offsets,**envelope)
    if angles:
        raise ValueError("Angular bounds require --angle-fit")
    if offset_fit:
        if rate_cap_n_s is not None:
            raise ValueError("--offset-fit uses the documented 1070 N/s ramp")
        return offset_fit_study(data,**offsets,**envelope)
    if offsets:
        raise ValueError("Center offsets require --offset-fit")
    if envelope_fit:
        if rate_cap_n_s is not None:
            raise ValueError("--envelope-fit uses the documented 1070 N/s ramp")
        return envelope_fit_study(data,**envelope)
    if envelope:
        raise ValueError("Installation dimensions require --envelope-fit or --offset-fit")
    if lightweight:
        if rate_cap_n_s is not None:
            raise ValueError("--lightweight uses the documented 1070 N/s ramp")
        return lightweight_study(data)
    if overload:
        if rate_cap_n_s is not None:
            raise ValueError("--overload uses the documented transfer settings")
        return overload_study(data)
    if transverse:
        if rate_cap_n_s is not None:
            raise ValueError("--transverse is a static load study")
        return transverse_study(data)
    if command_structure:
        if rate_cap_n_s is not None:
            raise ValueError("--command-structure replays its documented rate settings")
        return command_structure_study(data)
    if command_window:
        if rate_cap_n_s is not None:
            raise ValueError("--command-window replays its documented rate settings")
        return command_window_study(data)
    if period_budget:
        return period_budget_study(data,rate_cap_n_s)
    if jitter:
        return jitter_study(data,rate_cap_n_s)
    if phase:
        cases = []
        for period in (100,500,1000):
            case = rate_grid_study(data,rate_cap_n_s,tick_period_us=period,arbitrary_phase=True)
            synced = rate_grid_study(data,rate_cap_n_s,tick_period_us=period)
            case["synchronized_minimum_rate_n_s"] = synced["minimum_passing"]["rate_n_s"]
            cases.append(case)
        return dict(phase="First tick offset is arbitrary in [0, period). The observation delay has supremum one period.",
                    cases=cases)
    if ticks:
        return dict(phase="Approach starts on tick zero. Readiness is observed on the first tick at or after completion.",
                    cases=[rate_grid_study(data,rate_cap_n_s,tick_period_us=p) for p in (100,500,1000)])
    if rate_grid:
        return rate_grid_study(data,rate_cap_n_s)
    if rate_cap_n_s is not None:
        raise ValueError("--rate-cap-n-s requires --rate-grid, --ticks, --phase, --jitter or --period-budget")
    if delay_budget:
        return delay_budget_study(data)
    if redesign_timing:
        return redesign_timing_study(data)
    if redesign:
        return redesign_study(data)
    if supports or shortfall or reserve:
        return support_study(data,shortfall,reserve)
    if tolerance or diameters:
        return bore_limits(data,20 if diameters else 0)
    if torsion or bending:
        return shaft_screen(data,bending)
    components = components or shaft
    dynamics = dynamics or components
    uncertainty = uncertainty or dynamics
    select = select or uncertainty
    ready = ready or select
    approach = approach or ready
    screw = screw or approach
    jaw_limit = jaw_limit or screw
    grid = grid or jaw_limit
    tracking = tracking or grid
    preload_range = preload_range or tracking
    pressure = pressure or preload_range
    pads = pads or pressure
    contacts = contacts or pads
    grasp = grasp or contacts
    pickup = pickup or grasp
    release = release or pickup
    cycle = cycle or release
    rms = rms or cycle
    envelopes = envelopes or rms
    rotor = rotor or envelopes
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    fixture, install = read("plate-limits"), read("installation")
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses, masses = read("mount-poses"), read("flex-masses")
    y = -.063335
    cable = dict(name="harness",linear_density_kg_m=install["linear_density_kg_m"],
                 bend_radii_m=install["bend_radii_m"],points_m=[[.02,0,0],[.02,y,0],[.20,y,0],[.20,0,0]])
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059],
                fixture_mass_kg=fixture["assembly_g"]/1000,fixture_com_m=fixture["com_m"],
                bolt_hardware=read("bolt-mass")["bolt_hardware"],cable_routes=[cable])
    rows = []
    for route, anchor, rest in [
        (["extended","folded","primary","tilted","extended"], [.60,.20,.25], .50),
        (["folded","tilted"], [.20,0,-.20], .35),
        (["folded","primary","tilted"], [.20,0,-.20], .35),
        (["folded","primary","tilted"], [.20,0,-.20], .37),
    ]:
        lead = dict(name="lead",point_m=[.11,y,0],anchor_world_m=anchor,
                    rest_length_m=rest,stiffness_n_m=.5,max_extension_m=.15,max_tension_n=.08)
        if rotor and rest==.37:
            catalog = read("cost")["axes"]
            inertias,curves = {},{}
            for row in bom:
                axis = row["axis"]
                drive, = [d for d in catalog[axis]["drives"] if d["name"]==row["drive"]
                          and d["ratio"]==float(row["ratio"])]
                inertias[axis] = drive["input_inertia_kg_m2"]
                curves[axis] = dict(motor_running_curve=drive["motor_running_curve"],
                                    running_transfer_efficiency=drive["running_transfer_efficiency"])
            if cycle:
                schedules = [(d,None) for d in ([0,0,0,0,0],[0,0,2,0,0],[0,0,0,0,2],[0,0,2,0,2])]
                if release:
                    schedules = [([0,0,0,0,2],t) for t in (0,1,2)]
                for dwell,pre in schedules:
                    spec = dict(waypoints=route+route[-2::-1],intervals_per_segment=80,
                                segment_durations_s=[2,4,4,2],waypoint_dwell_s=dwell,
                                motor_rotor_inertia_kg_m2=inertias,motor_running_envelopes=curves)
                    if release:
                        spec["payload_release"] = dict(waypoint_index=2,pre_release_dwell_s=pre,post_release_dwell_s=2-pre)
                    if pickup:
                        spec.update(waypoints=["primary","folded","primary","tilted","primary"],
                                    segment_durations_s=[2,2,4,4],waypoint_dwell_s=[0]*5,
                                    payload_pickup=dict(waypoint_index=1,pre_pickup_dwell_s=pre,post_pickup_dwell_s=2-pre),
                                    payload_release=dict(waypoint_index=3,pre_release_dwell_s=1,post_release_dwell_s=1))
                    trial = dict(load,payload_com_m=[-.1045,*load["payload_com_m"][1:]],spring_tethers=[lead],
                                 static_holding_path=spec)
                    if grasp:
                        if pre!=1:
                            continue
                        if pads:
                            center = trial["payload_com_m"]
                            midpoint = [center[0]+.005,*center[1:]]
                            cases = [(mu,r,300.) for mu,r in ((.3,20),(.4,10),(.4,15),(.4,20),(.6,10))]
                            if pressure:
                                cases = [(.4,16,p) for p in (250,275,300,325,350)]+[(.4,15,300)]
                            if preload_range:
                                cases = [(.4,r,300.) for r in (14,15,15.5,16,17,20)]
                            if tracking:
                                cases = [(.4,r,p) for r,p in ((15.5,289),(16,289),(16,300),(17,300))]
                            if grid:
                                cases = [(.4,r,289.,step) for r,step in ((16,1),(16,5),(16,15),(17,15))]
                            if jaw_limit:
                                cases = [(.4,17,315.,15,cap) for cap in (395,400,420,426,427,460)]
                            if screw:
                                cases = [(.4,17,300.,15,420,torque) for torque in (.090,.094,.096,.098,.099,.110)]
                            if approach:
                                cases = [(.4,17,300.,15,420,.110,ratio,gap)
                                         for ratio,gap in ((3,.024),(4,.024),(5,.024),(6,.024),(4,.006))]
                            if ready:
                                cases = [(.4,17,p,15,420,.110,4,.024,rate)
                                         for p,rate in ((270,1000),(285,1000),(300,1000),(300,1013),(300,1014))]
                            if select:
                                cases = [(.4,17,300.,15,420,.110,4,.024,1000,budget,deadline)
                                         for budget,deadline in ((1.05,1.338),(1.05,1.339),(1.05,1.35),
                                                                 (1.05,1.354),(1.,1.354))]
                            if uncertainty:
                                cases = [(.4,17,300.,15,420,.110,4,.024,1000,1.05,1.354,delay,loss)
                                         for delay,loss in ((0,0),(.002,.01),(.005,.03),(.005,.04))]
                            if dynamics:
                                cases = [(.4,17,300.,15,420,.110,4,.024,1000,1.05,1.354,.002,.01,torque)
                                         for torque in (.085,.090,.096,.097,.101)]
                            if components:
                                base = next(case for case in cases if case[-1]==.096)
                                cases = [(*base,dict(motor_rotor_inertia_kg_m2=rotor_j,
                                         screw_inertia_kg_m2=screw_j,moving_mass_per_jaw_kg=mass))
                                         for rotor_j,screw_j,mass in ((98e-6,16e-6,.5),(98e-6,16e-6,.25),
                                                                      (98e-6,12e-6,.5),(97e-6,16e-6,.5))]
                            if shaft:
                                cases = [(*base,dict(motor_rotor_inertia_kg_m2=98e-6,moving_mass_per_jaw_kg=.5,
                                         screw_shaft=dict(outer_diameter_m=.018,inner_diameter_m=bore/1000,
                                                          length_m=.2,density_kg_m3=7850)))
                                         for bore in bores]
                            for mu,radius_mm,preload,*settings in cases:
                                spec["parallel_jaw_grasp"] = dict(jaw_normal_tool=[0,1,0],friction_coefficient=mu,
                                    preload_per_jaw_n=preload,contact_spacing_m=.08,contact_midpoint_tool_m=midpoint,
                                    soft_finger_pad_radius_m=radius_mm/1000)
                                if pressure:
                                    spec["parallel_jaw_grasp"]["max_mean_pad_pressure_pa"] = 500000.
                                if tracking:
                                    spec["parallel_jaw_grasp"]["preload_tolerance_n"] = 10.
                                if grid:
                                    spec["parallel_jaw_grasp"]["preload_step_n"] = settings[0]
                                if jaw_limit:
                                    spec["parallel_jaw_grasp"]["max_jaw_force_n"] = settings[1]
                                if screw:
                                    spec["parallel_jaw_grasp"]["opposed_screw_drive"] = dict(
                                        lead_per_jaw_m_per_rev=.002,motor_to_screw_ratio=4,
                                        closing_efficiency=.5,motor_torque_limit_nm=settings[2])
                                if approach:
                                    drive = spec["parallel_jaw_grasp"]["opposed_screw_drive"]
                                    drive["motor_to_screw_ratio"] = settings[3]
                                    drive["free_approach"] = dict(gap_reduction_m=settings[4],time_budget_s=1.05,
                                        motor_max_speed_rad_s=200,motor_max_acceleration_rad_s2=800)
                                if ready:
                                    drive["free_approach"]["force_buildup"] = dict(
                                        mean_preload_ramp_n_s=settings[5],settling_allowance_s=.05,ready_deadline_s=1.35)
                                if select:
                                    drive["free_approach"]["time_budget_s"] = settings[6]
                                    drive["free_approach"]["force_buildup"]["ready_deadline_s"] = settings[7]
                                if uncertainty:
                                    drive["free_approach"]["force_buildup"].update(
                                        controller_delay_s=settings[8],ramp_rate_shortfall_fraction=settings[9])
                                if dynamics:
                                    drive["free_approach"]["motor_dynamics"] = dict(equivalent_inertia_kg_m2=.0001,
                                        drag_torque_nm=.02,available_dynamic_torque_nm=settings[10])
                                if components:
                                    motor = drive["free_approach"]["motor_dynamics"]
                                    del motor["equivalent_inertia_kg_m2"]
                                    motor["inertia_components"] = settings[11]
                                    if tolerance_um:
                                        stock = settings[11]["screw_shaft"]
                                        if outer_um:
                                            stock["outer_diameter_limits_m"] = [(18000+d)/1e6 for d in (-outer_um,outer_um)]
                                        nominal = round(stock["inner_diameter_m"]*1e6)
                                        stock.update(inner_diameter_limits_m=[(nominal+d)/1e6 for d in (-tolerance_um,tolerance_um)],
                                            static_bending=dict(center_load_n=100,young_modulus_pa=200e9,
                                                                max_stress_pa=15e6,max_deflection_m=20e-6),
                                            static_torsion=dict(torque_nm=.4,shear_modulus_pa=80e9,
                                                                max_shear_stress_pa=10e6,max_twist_rad=.00014))
                                report = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]
                                grasp_result = report["static_holding_path"]["parallel_jaw_grasp"]
                                if preload_range:
                                    pad = grasp_result["soft_finger_pad"]
                                    interval = pad["constant_preload_interval"]
                                    assert pad["passes"] == interval["specified_preload_passes"]
                                    if screw:
                                        interval = dict(interval,opposed_screw_drive=pad["opposed_screw_drive"])
                                        if ready:
                                            motion = pad["opposed_screw_drive"]["free_approach"]
                                            buildup = motion["force_buildup"]
                                            interval["ready_and_grip_pass"] = (motion["passes"] and
                                                buildup.get("worst_case",buildup)["passes"] and
                                                interval["command_tracking"]["command_grid"]["specified_command_passes"])
                                            if select:
                                                grid_result = interval["command_tracking"]["command_grid"]
                                                choice = grid_result["ready_selection"]
                                                assert choice["specified_command_passes"]==interval["ready_and_grip_pass"]
                                                if dynamics:
                                                    rows.append(dict(inputs=grasp_result["inputs"],dynamics=motion["motor_dynamics"],
                                                        approach_s=motion["minimum_time_s"],status=choice["status"],
                                                        nominal_torque=choice["nominal_selection"]["minimum_dynamic_motor_torque"],
                                                        bounded_torque=choice["minimum_dynamic_motor_torque"],
                                                        command_n=choice["recommended_command_n"],ready_s=choice["minimum_ready_time_s"]))
                                                    continue
                                                rows.append(dict(inputs=grasp_result["inputs"],
                                                    mechanical_choice_n=grid_result["recommended_command_n"],
                                                    ready_selection=choice))
                                                continue
                                    elif jaw_limit:
                                        interval = dict(interval,jaw_force=pad["jaw_force"])
                                    rows.append(dict(center_m=center,inputs=grasp_result["inputs"],**interval))
                                    continue
                                rows.append(dict(center_m=center,inputs=grasp_result["inputs"],
                                                 point_passes=grasp_result["passes"],**grasp_result["soft_finger_pad"]))
                            continue
                        if contacts:
                            for spacing,dx,dy in [(.08,0,0),(.08,0,.015),(.08,0,-.015),(.14,0,-.015),(.08,.005,0)]:
                                center = trial["payload_com_m"]
                                midpoint = [center[0]+dx,center[1]+dy,center[2]]
                                spec["parallel_jaw_grasp"] = dict(jaw_normal_tool=[0,1,0],friction_coefficient=.4,
                                    preload_per_jaw_n=300.,contact_spacing_m=spacing,contact_midpoint_tool_m=midpoint)
                                report = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]
                                rows.append(dict(center_m=center,**report["static_holding_path"]["parallel_jaw_grasp"]))
                            continue
                        for normal in ([0,1,0],[0,0,1]):
                            for mu in (.3,.4,.6):
                                spec["parallel_jaw_grasp"] = dict(jaw_normal_tool=normal,friction_coefficient=mu,
                                                                 preload_per_jaw_n=300.)
                                report = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]
                                rows.append(report["static_holding_path"]["parallel_jaw_grasp"])
                        continue
                    path = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]["static_holding_path"]
                    running = path["rotor_torque"]["running_envelopes"]
                    rows.append(dict(waypoints=spec["waypoints"],motion_s=spec["segment_durations_s"],dwell_s=spec["waypoint_dwell_s"],
                                     speed_pass=path["speed_ratings"]["passes"],curve_passes=running["curve_passes"],
                                     continuous_rms_passes=running["continuous_rms_passes"],
                                     by_joint={axis:v["rms"] for axis,v in running["by_joint"].items()}))
                    if release:
                        rows[-1].update(release=path["payload_release"],sample_count=path["samples_evaluated"])
                    if pickup:
                        rows[-1].update(pickup=path["payload_pickup"],motor_peak_pass=running["motor_peak_passes"],
                                        gearbox_pass=path["rotor_torque"]["gearbox_output_passes"])
                continue
            for first in (1,2,4):
                for factor,n in ([(0,40),(0,80),(0,160)] if rms else [(0,80),(1,80)]):
                    spec = dict(waypoints=route,intervals_per_segment=n,segment_durations_s=[first,4],
                                motor_rotor_inertia_kg_m2={k:factor*v for k,v in inertias.items()})
                    if envelopes:
                        spec["motor_rotor_inertia_kg_m2"] = inertias
                        spec["motor_running_envelopes"] = {
                            k:dict(v,motor_braking_curve=v["motor_running_curve"]) if factor else v
                            for k,v in curves.items()}
                    trial = dict(load,payload_com_m=[-.1045,*load["payload_com_m"][1:]],spring_tethers=[lead],
                                 static_holding_path=spec)
                    path = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]["static_holding_path"]
                    record = path["rotor_torque"]
                    if rms:
                        running = record["running_envelopes"]
                        rows.append(dict(durations_s=spec["segment_durations_s"],intervals_per_segment=n,
                                         curve_passes=running["curve_passes"],continuous_rms_passes=running["continuous_rms_passes"],
                                         by_joint={axis:v["rms"] for axis,v in running["by_joint"].items()}))
                        continue
                    if envelopes:
                        record = dict(braking_assumption="symmetric" if factor else "unspecified",
                                      **record["running_envelopes"])
                    rows.append(dict(inputs=spec,payload_kg=trial["payload_kg"],center_m=trial["payload_com_m"],
                                     **record))
            continue
        if rotor:
            continue
        if timed or speed:
            if rest!=.37:
                continue
            schedules = [(1,1),(2,2),(4,4),(.35,4),(.5,4),(1,4),(2,4),(3,4)] if speed else [(t,t) for t in (1,2,4,8,16)]
            for durations in schedules:
                for n in ((80,) if speed else (40,80)):
                    spec = dict(waypoints=route,intervals_per_segment=n,segment_durations_s=list(durations),
                                size_payload=True)
                    trial = dict(load,payload_com_m=[-.1045,*load["payload_com_m"][1:]],spring_tethers=[lead],
                                 static_holding_path=spec)
                    path = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]["static_holding_path"]
                    if speed:
                        rows.append(dict(durations_s=durations,speed=path["speed_ratings"],
                                         peak_pass=path["all_peak_checks_pass"],
                                         continuous_proxy_pass=path["all_continuous_proxy_checks_pass"],
                                         capacity_kg={k:v["maximum_payload_kg"] for k,v in path["payload_capacity"].items()}))
                        continue
                    rows.append(dict(center_m=trial["payload_com_m"],inputs=spec,samples=path["samples_evaluated"],
                                     capacity=path["payload_capacity"]))
            continue
        if acceleration:
            if rest!=.37:
                continue
            spec = dict(waypoints=route,intervals_per_segment=80,payload_com_tolerance_m=[.0004]*3,size_payload=True)
            for vector in ([0,0,0],[0,.01,0],[0,.02,0],[0,.10,0],[0,-.10,0],[.1,0,0],[0,0,.1]):
                trial = dict(load,payload_com_m=[-.1045,*load["payload_com_m"][1:]],spring_tethers=[lead],
                             static_holding_path=spec,payload_linear_acceleration_world_m_s2=vector)
                result = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]
                path = result["static_holding_path"]
                rows.append(dict(acceleration_world_m_s2=vector,center_m=trial["payload_com_m"],inputs=spec,
                                 samples=path["samples_evaluated"],capacity=path["payload_capacity"]))
            continue
        if placement or capacity:
            if rest!=.37:
                continue
            cases = [(-.104,.0002),(-.104,.0004),(-.1045,.0004)]
            for x,half in cases:
                spec = dict(waypoints=route,intervals_per_segment=80,payload_com_tolerance_m=[half]*3)
                trial = dict(load,payload_com_m=[x,*load["payload_com_m"][1:]],
                             spring_tethers=[lead],static_holding_path=spec)
                if capacity:
                    for intervals in (1,80):
                        trial["static_holding_path"] = dict(spec,intervals_per_segment=intervals,size_payload=True)
                        result = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]
                        path = result["static_holding_path"]
                        rows.append(dict(center_m=trial["payload_com_m"],inputs=path["inputs"],
                                         samples=path["samples_evaluated"],capacity=path["payload_capacity"]))
                    continue
                path = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]["static_holding_path"]
                rows.append(dict(lead=lead,inputs=spec,samples=path["samples_evaluated"],**path["placement_tolerance"]))
            continue
        for intervals in (1,40,80):
            spec = dict(waypoints=route,intervals_per_segment=intervals)
            trial = dict(load,spring_tethers=[lead],static_holding_path=spec,spring_tether_path=spec)
            result = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]
            rows.append(dict(payload_kg=trial["payload_kg"],lead=lead,spring_peak=result["spring_tether_path"]["tethers"]["lead"],**result["static_holding_path"]))
    return rows


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--robust-fit",action="store_true",help="Select stock on a refined bore grid for three mounting tolerance scales")
    mode.add_argument("--runout",action="store_true",help="Replay same-position fit including pure OD and bore eccentricities")
    parser.add_argument("--od-runout-um",type=float,help="OD center radial eccentricity amplitude in µm (10 for --runout)")
    parser.add_argument("--bore-runout-um",type=float,help="Bore center radial eccentricity amplitude in µm (4 for --runout)")
    mode.add_argument("--span-fit",action="store_true",help="Evaluate bending and mating-axis drift at the same span location")
    mode.add_argument("--angle-fit",action="store_true",help="Screen independent stationary housing and insert axis tilts")
    parser.add_argument("--housing-angle-mrad",type=float,help="Housing tilt bound from the left support datum (default 0.1 mrad)")
    parser.add_argument("--passage-angle-mrad",type=float,help="Insert tilt bound from the left support datum (default 0.05 mrad)")
    mode.add_argument("--offset-fit",action="store_true",help="Screen shaft deflection and radial installation offsets")
    parser.add_argument("--housing-offset-um",type=int,help="Maximum radial housing center offset (default 40 µm)")
    parser.add_argument("--passage-offset-um",type=int,help="Maximum radial insert center offset (default 20 µm)")
    mode.add_argument("--envelope-fit",action="store_true",help="Choose lightest stock within a concentric housing and insert envelope")
    parser.add_argument("--housing-id-um",type=int,help="Minimum housing ID in µm (study default 19600)")
    parser.add_argument("--insert-od-um",type=int,help="Maximum insert OD in µm (study default 13800)")
    parser.add_argument("--housing-radial-clearance-um",type=int,help="Required housing radial clearance in µm (default 100)")
    parser.add_argument("--passage-radial-clearance-um",type=int,help="Required passage radial clearance in µm (default 100)")
    mode.add_argument("--lightweight",action="store_true",help="Compare qualified transfer shaft bore and OD candidates by mass and inertia")
    mode.add_argument("--overload",action="store_true",help="Resize the stock under 105 N transverse load and replay pickup timing")
    mode.add_argument("--transverse",action="store_true",help="Bracket allowable static midspan load for each grip command")
    mode.add_argument("--command-structure",action="store_true",help="Intersect transfer timing with command-specific shaft loading")
    mode.add_argument("--command-window",action="store_true",help="Intersect transfer mechanical commands with controller timing")
    mode.add_argument("--period-budget",action="store_true",help="Find the longest guaranteed controller period under a ramp cap")
    mode.add_argument("--jitter",action="store_true",help="Screen bounded sampling jitter and a skipped readiness update")
    mode.add_argument("--phase",action="store_true",help="Select ramp settings robust to an arbitrary first readiness tick")
    mode.add_argument("--ticks",action="store_true",help="Select whole-N/s ramp settings with tick-sampled readiness")
    mode.add_argument("--rate-grid",action="store_true",help="Select the minimum integer ramp meeting the reserved pickup deadline")
    parser.add_argument("--rate-cap-n-s",type=float,help="Optional available nominal ramp cap for --rate-grid, --ticks, --phase, --jitter or --period-budget (N/s)")
    mode.add_argument("--delay-budget",action="store_true",help="Size transfer controller delay and force ramp at fixed command")
    mode.add_argument("--redesign-timing",action="store_true",help="Replay the original transfer command at redesigned shaft diameter corners")
    mode.add_argument("--redesign",action="store_true",help="Select the smallest structural OD on the transfer shaft design grid")
    mode.add_argument("--reserve",action="store_true",help="Size supports with an explicit displacement allowance")
    mode.add_argument("--shortfall",action="store_true",help="Allow a five percent shortfall in right support stiffness")
    mode.add_argument("--supports",action="store_true",help="Replay passing diameter cases with compliant supports")
    mode.add_argument("--diameters",action="store_true",help="Combine ±20 µm outside diameter and ±100 µm bore tolerances")
    mode.add_argument("--tolerance",action="store_true",help="Check the 285 N command with ±100 µm bore limits")
    mode.add_argument("--bending",action="store_true",help="Combine shaft bending, torsion and pickup timing")
    mode.add_argument("--torsion",action="store_true",help="Check static torsion against the archived shaft timing study")
    mode.add_argument("--shaft",action="store_true",help="Compare opposed screw bores using a smooth annular shaft")
    mode.add_argument("--components",action="store_true",help="Compare rotor, screw and jaw inertia at 0.096 Nm")
    mode.add_argument("--dynamics",action="store_true",help="Check free motion torque under inertia and drag")
    mode.add_argument("--uncertainty",action="store_true",help="Select commands under ramp shortfall and delay")
    mode.add_argument("--select",action="store_true",help="Select feasible commands as the pickup deadline changes")
    mode.add_argument("--ready",action="store_true",help="Check approach, preload ramp and settling against a pickup deadline")
    mode.add_argument("--approach",action="store_true",help="Compare screw reductions against approach time and force constraints")
    mode.add_argument("--screw",action="store_true",help="Size an opposed screw for the 17 mm pads")
    mode.add_argument("--jaw-limit",action="store_true",help="Compare per-jaw reaction limits at 15 N command increments")
    mode.add_argument("--grid",action="store_true",help="Select discrete jaw commands under tracking error")
    mode.add_argument("--tracking",action="store_true",help="Screen jaw commands with a 10 N tracking tolerance")
    mode.add_argument("--preload",dest="preload_range",action="store_true",help="Find constant jaw preload bounds by pad radius")
    mode.add_argument("--pressure",action="store_true",help="Compare pad pressure against a hypothetical 0.5 MPa ceiling")
    mode.add_argument("--pads",action="store_true",help="Compare finite circular finger pads on the eccentric grip")
    mode.add_argument("--contacts",action="store_true",help="Compare jaw spacing and contact offsets")
    mode.add_argument("--grasp",action="store_true",help="Screen jaw preload for the timed pickup and release")
    mode.add_argument("--pickup",action="store_true",help="Compare pickup timing on a closed pick-and-place cycle")
    mode.add_argument("--release",action="store_true",help="Release the workpiece during a two-second hold")
    mode.add_argument("--cycle",action="store_true",help="Compare loaded return and dwell schedules")
    mode.add_argument("--rms",action="store_true",help="Compare transfer RMS torque against motor ratings")
    mode.add_argument("--envelopes",action="store_true",help="Check running curves and separate braking assumptions")
    mode.add_argument("--rotor",action="store_true",help="Compare ideal motor loads with catalog input inertia")
    mode.add_argument("--speed",action="store_true",help="Compare motor and gearbox speeds with payload screens")
    mode.add_argument("--timed",action="store_true",help="Derive payload acceleration from timed joint motion")
    mode.add_argument("--acceleration",action="store_true",help="Compare prescribed payload inertial loads")
    mode.add_argument("--capacity",action="store_true",help="Compare waypoint and path payload limits")
    mode.add_argument("--placement",action="store_true",help="Screen payload placement on the 370 mm route")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
