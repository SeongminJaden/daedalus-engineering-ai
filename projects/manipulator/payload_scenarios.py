"""Find common stock gauges for named, discrete payload center-of-mass scenarios."""
from fractions import Fraction

import argparse
import json
import math
import sys

from .arm import build_arm
from .payload import load_waypoints
from .wall_sizing import POINT_ALLOWABLES, _mass_frontier, _root_stress_headroom, payload_tolerance_rank, add_static_arguments, displacement_point, minimum_holding_rating, select_walls


def _structural_measurements(point, report):
    for check, field, allowable, unit in POINT_ALLOWABLES:
        if allowable in report:
            details = dict(location=point.get(check+"_link", "tool"), pose=point[check+"_pose"])
            if check == "target":
                details["standoff_m"] = point["governing_standoff_m"]
            yield check, point[field], report[allowable], unit, details
    for group in ("root_normal", "principal"):
        for mode, allowable in report.get(group+"_allowables_pa", {}).items():
            check = f"{group}_{mode}"
            measure = point[check]
            details = dict(location=measure["link"], pose=measure["pose"], signed_pa=measure["signed_pa"])
            if "corner" in measure:
                details["corner"] = measure["corner"]
            yield check, measure.get("demand_pa", abs(measure["signed_pa"])), allowable, "Pa", details
    for link, col in point.get("columns", {}).items():
        if col["status"] == "passes":
            yield "column_compression", report["buckling_min_factor"]*col["compression_n"], col["model_capacity_n"], "N", dict(
                location=link, pose=col["pose"], model=col["model_branch"])
    for face, plate in point.get("root_plates", {}).items():
        if plate["status"] == "passes":
            allowable = plate.get("allowable_compression_pa", plate["ideal_critical_pa"])
            yield "plate_compression", plate["compression_pa"], allowable, "Pa", dict(location=face, pose=plate["pose"])


def _update_structural_margins(margins, row, report, scenario, center):
    cases = [("target", report["target_kg"], row)]
    if "reserve_case" in row:
        cases.append(("reserve", report["reserve_case_payload_kg"], row["reserve_case"]))
    for case, mass, result in cases:
        for endpoint, actual in result.get("endpoints", {"nominal": result}).items():
            for check, demand, allowable, unit, details in _structural_measurements(actual, report):
                spare = allowable-demand
                if check not in margins or spare < margins[check]["spare"]:
                    margins[check] = dict(demand=demand, allowable=allowable, spare=spare, unit=unit,
                            witness=dict(scenario=scenario, payload_com_m=center, load_case=case, payload_kg=mass,
                                         endpoint=endpoint, upper_wall_m=actual["upper_wall_m"],
                                         forearm_wall_m=actual["forearm_wall_m"], **details))


def _joint_envelope(cases, scope, *, load_labels=None):
    """Reduce signed actuator holding torques across the selected stock's load cases."""
    joints = {}
    for name, case in cases.items():
        for load, mass in (("target", scope["target_kg"]), ("reserve", scope.get("reserve_case_payload_kg"))):
            for endpoint, row in case.get(load+"_endpoints", {}).items():
                for pose, torques in row["holding_torques_nm"].items():
                    witness = dict(scenario=name, payload_com_m=case["payload_com_m"], load_case=load_labels[load] if load_labels else load, payload_kg=mass,
                                   endpoint=endpoint, upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"],
                                   pose=pose, joints_rad=scope["poses_rad"][pose])
                    for joint, value in torques.items():
                        entry = joints.setdefault(joint, {})
                        if "min_nm" not in entry or value < entry["min_nm"]:
                            entry.update(min_nm=value, min_witness=witness)
                        if "max_nm" not in entry or value > entry["max_nm"]:
                            entry.update(max_nm=value, max_witness=witness)
                        if "peak_signed_nm" not in entry or abs(value) > abs(entry["peak_signed_nm"]):
                            entry.update(peak_signed_nm=value, governing_witness=witness)
    factor = scope["torque_margin"]
    for joint, entry in joints.items():
        required = factor * abs(entry["peak_signed_nm"])
        rating = scope["torque_limits_nm"][joint]
        entry.update(required_nm=required, rating_nm=rating, spare_nm=rating-required,
                     utilization=required/rating)
    return dict(unit="N m", torque_margin=factor, joints=joints,
                highest_utilization_joint=max(joints, key=lambda joint: joints[joint]["utilization"]),
                least_spare_joint=min(joints, key=lambda joint: joints[joint]["spare_nm"]))


def _static_drives(rows):
    if rows is None:
        return {}
    names = {j.name for j in build_arm().actuated_joints()}
    drives = {}
    for joint, ratio, factor in rows:
        if joint not in names or joint in drives:
            raise ValueError(f"Unknown or repeated static drive joint: {joint!r}")
        ratio, factor = float(ratio), float(factor)
        if not math.isfinite(ratio) or abs(ratio) < 1 or not 0 < factor <= 1:
            raise ValueError("Static drive requires a finite signed reduction of magnitude >= 1 and a factor in (0, 1]")
        drives[joint] = (ratio, factor)
    return drives


def _rated_drives(rows, drives):
    ratings = {}
    for joint, rating in rows or ():
        rating = float(rating)
        if joint not in drives or joint in ratings or not math.isfinite(rating) or rating <= 0:
            raise ValueError("Each motor rating requires a distinct modeled drive and a finite positive torque")
        ratings[joint] = rating
    return ratings


def _drive_speed_checks(rows, drives):
    checks = {}
    for joint, joint_speed, motor_limit in rows or ():
        joint_speed, motor_limit = float(joint_speed), float(motor_limit)
        if (joint not in drives or joint in checks or not math.isfinite(joint_speed) or joint_speed < 0
                or not math.isfinite(motor_limit) or motor_limit <= 0):
            raise ValueError("Each speed check needs a distinct modeled drive, finite nonnegative joint speed and positive finite motor limit")
        ratio = abs(drives[joint][0])
        upper = None
        if joint_speed:
            bound = Fraction(motor_limit) / Fraction(joint_speed)
            upper = float(min(bound, sys.float_info.max))
            if upper > bound:
                upper = math.nextafter(upper, 0)
        demand = joint_speed * ratio
        checks[joint] = dict(required_joint_rad_s=joint_speed, motor_limit_rad_s=motor_limit,
                             required_motor_rad_s=demand if math.isfinite(demand) else None,
                             configured_abs_ratio=ratio, maximum_abs_ratio=upper,
                             passes=upper is None or ratio <= upper)
    return checks


def _minimum_reduction(required_nm, rating_nm, factor):
    # Evaluate products exactly, including subnormals. Round upward so the
    # reported ratio can be reused directly with the forward floating-point model.
    def round_up(value):
        number = float(value)
        return math.nextafter(number, math.inf) if number < value else number

    gain = Fraction(required_nm) / Fraction(rating_nm)
    try:
        ratio = round_up(max(1, gain / Fraction(factor)))
        if required_nm / (ratio * factor) > rating_nm:
            ratio = round_up(Fraction(round_up(gain)) / Fraction(factor))
    except (OverflowError, ValueError):
        return None
    return ratio if math.isfinite(ratio) else None


def _shared_reduction(intervals, joints, catalog=None):
    lower = [intervals[j]["minimum_abs_ratio"] for j in joints]
    upper = [intervals[j]["maximum_abs_ratio"] for j in joints]
    lo = None if None in lower else max(lower)
    hi = min((v for v in upper if v is not None), default=None)
    result = dict(joints=list(joints), minimum_abs_ratio=lo, maximum_abs_ratio=hi,
                feasible=lo is not None and (hi is None or lo <= hi),
                lower_limiting_joints=[j for j, value in zip(joints, lower) if value == lo],
                upper_limiting_joints=[j for j, value in zip(joints, upper) if hi is not None and value == hi])
    if catalog is not None:
        result["catalog_abs_ratios"] = catalog
        result["viable_abs_ratios"] = [r for r in catalog if lo is not None and lo <= r and (hi is None or r <= hi)]
    return result


def _catalog_drive_demands(ratio, joints, row, drives, ratings, speeds, holding_headroom=0., speed_headroom=0.):
    demands = {}
    for joint in joints:
        req = row["minimum_reductions"][joint]
        speed = speeds[joint]
        torque_nm = req["required_joint_nm"] / (ratio * drives[joint][1])
        omega = ratio * speed["required_joint_rad_s"]
        torque_use = torque_nm / ratings[joint]
        speed_use = omega / speed["motor_limit_rad_s"]
        upper = speed["maximum_abs_ratio"]
        lower = req["minimum_abs_ratio"]
        demands[joint] = dict(motor_holding_nm=torque_nm if math.isfinite(torque_nm) else None,
                motor_speed_rad_s=omega if math.isfinite(omega) else None,
                holding_utilization=torque_use if math.isfinite(torque_use) else None,
                speed_utilization=speed_use if math.isfinite(speed_use) else None,
                holding_passes=lower is not None and ratio >= lower, speed_passes=upper is None or ratio <= upper)
        if holding_headroom or speed_headroom:
            cap_nm = Fraction(ratings[joint]) * (1-Fraction(holding_headroom))
            cap_rad_s = Fraction(speed["motor_limit_rad_s"]) * (1-Fraction(speed_headroom))
            torque_ok = Fraction(req["required_joint_nm"]) <= cap_nm*Fraction(ratio)*Fraction(drives[joint][1])
            speed_ok = Fraction(ratio)*Fraction(speed["required_joint_rad_s"]) <= cap_rad_s
            demands[joint]["holding_passes"] &= torque_ok
            demands[joint]["speed_passes"] &= speed_ok
    return dict(abs_ratio=ratio, joints=demands,
                passes=all(d["holding_passes"] and d["speed_passes"] for d in demands.values()))


def _scenario_case(row, center):
    nominal = {k:v for k,v in row.items() if k not in ("endpoints", "reserve_case", "selection_result", "paired_structural_qualification")}
    case = dict(payload_com_m=center, target_endpoints=row.get("endpoints", {"nominal": nominal}))
    reserve = row.get("reserve_case")
    if reserve is not None:
        case["reserve_endpoints"] = reserve.get("endpoints", {"nominal": reserve})
    return case


def _motor_envelope(envelope, drives, ratings):
    motors = {}
    for joint, (ratio, factor) in drives.items():
        output = envelope["joints"][joint]
        gain = ratio * factor
        low, high = ("min", "max") if gain > 0 else ("max", "min")
        lower = output[low+"_nm"]/gain
        upper = output[high+"_nm"]/gain
        required = output["required_nm"]/abs(gain)
        if not all(math.isfinite(t) for t in (lower, upper, required)):
            raise ValueError(f"Unrepresentable static motor torque for {joint}")
        motors[joint] = dict(signed_reduction=ratio, static_torque_factor=factor,
                min_nm=lower, max_nm=upper, required_nm=required,
                min_witness=output[low+"_witness"], max_witness=output[high+"_witness"],
                governing_witness=output["governing_witness"])
        if joint in ratings:
            motors[joint].update(continuous_standstill_rating_nm=ratings[joint],
                                 spare_nm=ratings[joint]-required, passes=required <= ratings[joint])
    return dict(unit="N m", torque_margin=envelope["torque_margin"], joints=motors)


def select_common_stock(candidates, objective):
    if objective == "max-symmetric-payload":
        return min((r for r in candidates if r["payload_tolerance"] is not None), key=payload_tolerance_rank, default=None)
    def rank(row):
        group = (row["arm_link_mass_kg"], row["upper_wall_m"], row["forearm_wall_m"])
        return (row["worst_displacement_m"], *group) if objective == "min-worst-displacement" else group

    return min(candidates, key=rank, default=None)


def _catalog_play(rows, limit_m, ratios, joints, poses, tcp_m, orientation_limit_rad, pointing):
    if rows is None and limit_m is None and tcp_m is None and orientation_limit_rad is None and pointing is None:
        return {}
    if not rows or limit_m is None or not ratios or not joints or len(joints) > 3:
        raise ValueError("Catalog backlash requires candidate ratios, up to three shared joints, spans and a TCP limit")
    spans = {ratio: {} for ratio in ratios}
    for ratio, joint, span in rows:
        ratio = float(ratio)
        if ratio not in spans or joint not in joints or joint in spans[ratio]:
            raise ValueError("Specify each candidate ratio and shared joint exactly once for catalog backlash")
        spans[ratio][joint] = float(span)
    if any(set(group) != set(joints) for group in spans.values()):
        raise ValueError("Missing catalog backlash span for a shared joint or candidate ratio")

    # The sweep uses the single-gear catalog, which also imports this selector.
    from .backlash_sweep import backlash_sweep
    point = (0., 0., 0.) if tcp_m is None else tcp_m
    return {ratio: backlash_sweep([(joint, group[joint]) for joint in joints], limit_m, tcp_m=point,
                                  waypoints=poses, orientation_limit_rad=orientation_limit_rad, pointing=pointing)
            for ratio, group in spans.items()}


def _common_service_interval(cases, centers, requested):
    for name, span in cases.items():
        if not span["feasible"]:
            return dict(feasible=False, min_payload_kg=None, max_payload_kg=None, requested_covered=False,
                        upper_payload_headroom_kg=None,
                        reason=span["reason"], infeasible_scenario=name, payload_com_m=centers[name],
                        scenario_interval=span)
    lower = max(cases, key=lambda name: cases[name]["min_payload_kg"])
    upper = min((name for name in cases if cases[name]["max_payload_kg"] is not None),
                key=lambda name:cases[name]["max_payload_kg"], default=None)
    low = cases[lower]["min_payload_kg"]
    high = cases[upper]["max_payload_kg"] if upper is not None else None
    feasible = high is None or low <= high
    return dict(feasible=feasible, min_payload_kg=low if feasible else None, max_payload_kg=high if feasible else None,
                upper_payload_headroom_kg=high - requested[1] if feasible and high is not None else None,
                lower_witness=dict(**cases[lower]["lower_witness"], scenario=lower, payload_com_m=centers[lower]),
                upper_witness=None if upper is None else dict(**cases[upper]["upper_witness"], scenario=upper,
                                                              payload_com_m=centers[upper]),
                requested_covered=feasible and requested[0] >= low and (high is None or requested[1] <= high))


def _hull_dimension(points):
    # Exact rank of the supplied binary coordinates avoids a scale-dependent tolerance.
    origin = list(map(Fraction, points[0]))
    edges = [[Fraction(v)-origin[i] for i,v in enumerate(p)] for p in points[1:]]
    a = edges[0]
    for b in edges[1:]:
        normal = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
        if any(normal):
            return 3 if any(sum(n*v for n,v in zip(normal,e)) for e in edges) else 2
    return 1


def _stock_at_center(stock, options, center):
    report = select_walls(**(options | {"upper_walls_m":[stock["upper_wall_m"]],
                          "forearm_walls_m":[stock["forearm_wall_m"]]}), payload_com_m=center)
    return report["candidates"][0]


def _travel_endpoint(stock, options, origin, delta, fraction):
    center = [x+fraction*d for x,d in zip(origin,delta)]
    candidate = _stock_at_center(stock, options, center)
    return dict(fraction=fraction, center_tool_m=center,
                interval=candidate["wall_endpoint_elastic_play_payload_interval"],
                covered=candidate["service_payload_range"]["passes"])


def _stroke_drive_choice(joint, ratio, factor, required, ratings, speeds, holding_headroom, speed_headroom):
    lower = _minimum_reduction(required, ratings[joint], factor)
    row = {"minimum_reductions": {joint:dict(required_joint_nm=required, minimum_abs_ratio=lower)}}
    demand = _catalog_drive_demands(ratio, [joint], row, {joint:(ratio,factor)}, ratings, speeds,
                                    holding_headroom, speed_headroom)
    axis = demand["joints"][joint]
    torque, speed = axis["motor_holding_nm"], axis["motor_speed_rad_s"]
    return dict(abs_ratio=ratio, static_torque_factor=factor, **axis, passes=demand["passes"],
                holding_spare_nm=None if torque is None else ratings[joint]-torque,
                speed_spare_rad_s=None if speed is None else speeds[joint]["motor_limit_rad_s"]-speed)


def _directional_root_stress(rows, centers, mass, options):
    modes = {}
    for mode in ("tension", "compression"):
        limit = options.get(f"root_{mode}_limit_pa")
        if limit is None:
            continue
        field = "root_normal_" + mode
        name = max(rows, key=lambda n:rows[n][field]["demand_pa"])
        row = rows[name]
        peak = row[field]
        endpoint = peak.get("endpoint", "nominal")
        point = row.get("endpoints", {"nominal":row})[endpoint]
        demand = peak["demand_pa"]
        utilization = demand / limit if limit else (None if demand else 0.)
        modes[mode] = dict(limit_pa=limit, demand_pa=demand, utilization=utilization,
                           headroom_pa=peak["spare_pa"], passes=peak["passes"],
                           witness=dict(payload_kg=mass, scenario=name, payload_com_m=centers[name],
                                        endpoint=endpoint, upper_wall_m=point["upper_wall_m"],
                                        forearm_wall_m=point["forearm_wall_m"], pose=peak["pose"],
                                        link=peak["link"], corner=peak["corner"], signed_pa=peak["signed_pa"]))
    if modes:
        ratios = {mode:(math.inf if row["utilization"] is None else row["utilization"])
                  for mode, row in modes.items()}
        return dict(modes=modes, governing_modes=[mode for mode, ratio in ratios.items() if ratio == max(ratios.values())])


def _service_directional_root(cases, masses, limits):
    measured = {}
    reversal_count = 0
    largest = None
    largest_range = None
    for name, case in cases.items():
        for endpoint, low in case["target_endpoints"].items():
            high = case["reserve_endpoints"][endpoint]
            location = dict(scenario=name, payload_com_m=case["payload_com_m"], endpoint=endpoint,
                            upper_wall_m=low["upper_wall_m"], forearm_wall_m=low["forearm_wall_m"])
            for pose, links in low["root_corner_stresses_pa"].items():
                for link, corners in links.items():
                    for corner, a in corners.items():
                        b = high["root_corner_stresses_pa"][pose][link][corner]
                        width = abs(b-a)
                        if largest_range is None or width > largest_range["range_pa"]:
                            largest_range = dict(**location, pose=pose, link=link, corner=corner,
                                lower_signed_pa=a, upper_signed_pa=b, range_pa=width,
                                amplitude_pa=width/2, mean_pa=a/2+b/2)
                        if min(a,b) < 0 < max(a,b):
                            reversal_count += 1
                            if largest is None or abs(b-a) > largest["swing_pa"]:
                                fraction = abs(a) / (abs(a) + abs(b))
                                largest = dict(**location, pose=pose, link=link, corner=corner,
                                    lower_signed_pa=a, upper_signed_pa=b, swing_pa=abs(b-a),
                                    zero_payload_kg=masses[0]+fraction*(masses[1]-masses[0]))
            for mode in limits:
                field = "root_normal_"+mode
                for mass, point in zip(masses, (low, high)):
                    peak = point[field]
                    if mode not in measured or peak["demand_pa"] > measured[mode]["demand_pa"]:
                        measured[mode] = dict(**peak, **location, payload_kg=mass)
    scores = {}
    for mode, peak in measured.items():
        demand, limit = peak["demand_pa"], limits[mode]
        score = demand/limit if limit else (math.inf if demand else 0.)
        scores[mode] = score
        peak.update(limit_pa=limit, utilization=score if math.isfinite(score) else None)
    return dict(payload_range_kg=list(masses), modes=measured,
                governing_modes=[mode for mode in scores if scores[mode] == max(scores.values())],
                reversing_corner_cases=reversal_count, largest_reversal=largest,
                maximum_corner_stress_range=largest_range)


def _stress_range_payload_span(cases, limit_pa, lower_kg):
    magnitude, name, endpoint, point = max(
        ((abs(point["root_stress_sensitivity"]["signed_pa_per_kg"]), name, endpoint, point)
         for name, case in cases.items() for endpoint, point in case["target_endpoints"].items()),
        key=lambda entry: entry[0])
    span = limit_pa / magnitude if magnitude else None
    return dict(maximum_span_kg=span, lower_payload_kg=lower_kg,
                upper_payload_kg=None if span is None else lower_kg+span,
                maximum_abs_pa_per_kg=magnitude, witness=dict(**point["root_stress_sensitivity"],
                    scenario=name, payload_com_m=cases[name]["payload_com_m"], endpoint=endpoint,
                    upper_wall_m=point["upper_wall_m"], forearm_wall_m=point["forearm_wall_m"]))


def _anchored_service_span(requested, range_span, intervals):
    low, high = requested
    blocked = [name for name, span in intervals.items() if not span["feasible"] or
               low < span["min_payload_kg"] or (span["max_payload_kg"] is not None and low > span["max_payload_kg"])]
    result = dict(lower_payload_kg=low, lower_covered=not blocked, blocking_intervals=blocked,
                  upper_payload_kg=None, maximum_span_kg=None, governing_upper=[], requested_covered=False)
    if blocked:
        return result
    bounds = {name:(span["max_payload_kg"], span.get("upper_witness")) for name, span in intervals.items()}
    bounds["stress_range"] = (range_span["upper_payload_kg"], range_span["witness"])
    upper = min((value for value, _ in bounds.values() if value is not None), default=None)
    result.update(upper_payload_kg=upper, maximum_span_kg=None if upper is None else upper-low,
                  requested_covered=upper is None or high <= upper,
                  governing_upper=[dict(source=name, witness=witness) for name, (value,witness) in bounds.items()
                                   if upper is not None and value == upper])
    return result


def _stroke_play_interval(stock, options, start, end, replacements, *, upper_budget=False):
    spans = dict(options["elastic_play_spans"]) | replacements
    adjusted = options | {"elastic_play_spans":list(spans.items())}
    centers = {"stroke_start":start, "stroke_end":end}
    requested = options["service_payload_range_kg"]
    if upper_budget:
        # The inverse interval is independent of the forward evaluation mass.
        adjusted.update(target_kg=requested[1], required_reserve_kg=0.)
    rows = {name:_stock_at_center(stock, adjusted, center) for name, center in centers.items()}
    intervals = {name:row["wall_endpoint_elastic_play_payload_interval"] for name, row in rows.items()}
    result = _common_service_interval(intervals, centers, requested)
    if upper_budget:
        name = max(rows, key=lambda n:rows[n]["governing_elastic_backlash"]["bound_m"])
        row = rows[name]
        witness = row["governing_elastic_backlash"]
        endpoint = row.get("endpoints", {"nominal":row})[witness["endpoint"]]
        budget = endpoint["elastic_backlash_budget"]
        point = budget["poses"][witness["pose"]]
        result["requested_upper_displacement"] = dict(
            payload_kg=requested[1], scenario=name, payload_com_m=centers[name],
            endpoint=witness["endpoint"], upper_wall_m=endpoint["upper_wall_m"],
            forearm_wall_m=endpoint["forearm_wall_m"], pose=witness["pose"],
            elastic_m=point["elastic_m"], backlash_bound_m=point["backlash_bound_m"],
            combined_bound_m=point["combined_bound_m"], shared_limit_m=budget["allowable_m"],
            headroom_m=witness["headroom_m"])
        stresses = {name:_root_stress_headroom(row, requested[1], 0., options["stress_limit_pa"])
                    for name, row in rows.items()}
        name = max(stresses, key=lambda n:stresses[n]["demand_pa"])
        stress = stresses[name]
        witness = stress["witness"]
        point = rows[name].get("endpoints", {"nominal":rows[name]})[witness["endpoint"]]
        witness.update(scenario=name, payload_com_m=centers[name],
                       upper_wall_m=point["upper_wall_m"], forearm_wall_m=point["forearm_wall_m"])
        result["requested_upper_root_stress"] = stress
        directional = _directional_root_stress(rows, centers, requested[1], options)
        if directional:
            result["requested_upper_directional_root_stress"] = directional
    return result


def _size_assembly_play(stock, options, start, end, spans, axes, ceiling, actual, drives_pass, additive=False):
    quantity = "additional_allowance_rad" if additive else "full_span_rad"
    accepted, rejected = "qualified_"+quantity, "excluded_"+quantity
    result = dict(joints=list(axes), search_ceiling_rad=ceiling, **{accepted:None, rejected:None})
    if additive:
        result["starting_upper_spans_rad"] = dict(spans)
    if len(axes) == 1:
        result["joint"] = axes[0]
    if not drives_pass:
        return dict(result, status="drive_check_failed")
    def evaluate(width):
        next_spans = spans | {axis:(spans[axis]+width if additive else width) for axis in axes}
        if next_spans == spans:
            return actual
        return _stroke_play_interval(stock, options, start, end, next_spans)
    upper = evaluate(ceiling)
    if upper["requested_covered"]:
        return dict(result, status="ceiling_qualified", qualified_interval=upper, **{accepted:ceiling})
    lower = evaluate(0.)
    if not lower["requested_covered"]:
        return dict(result, status="starting_allowances_insufficient" if additive else "zero_play_insufficient", excluded_interval=lower, **{rejected:0.})
    lo, hi = 0., ceiling
    for _ in range(14):
        mid = (lo+hi)/2
        interval = evaluate(mid)
        if interval["requested_covered"]:
            lo, lower = mid, interval
        else:
            hi, upper = mid, interval
    return dict(result, status="bracketed", **{accepted:lo, rejected:hi},
                qualified_interval=lower, excluded_interval=upper)


def _stroke_load_cases(stock, options, start, end, *, holding, corners):
    low, high = options["service_payload_range_kg"]
    gauges = dict(upper_walls_m=[stock["upper_wall_m"]], forearm_walls_m=[stock["forearm_wall_m"]])
    cases = {}
    for name, center in (("stroke_start", start), ("stroke_end", end)):
        case = dict(payload_com_m=center)
        for load, mass in (("target",low), ("reserve",high)):
            # Use both service masses exactly, independently of the design target and reserve.
            report = select_walls(**(options | gauges | dict(target_kg=mass, required_reserve_kg=0.,
                    report_holding_torques=holding, report_root_corners=corners)), payload_com_m=center)
            case[load+"_endpoints"] = _scenario_case(report["candidates"][0], center)["target_endpoints"]
        cases[name] = case
    return cases, report


def _size_drive_payload(stock, options, centers, span, drives, ratings, speeds, parts,
                        part_ratings, assembly, holding_headroom, speed_headroom, rating_reserve=None):
    low, high = span["lower_payload_kg"], span["upper_payload_kg"]
    result = dict(lower_payload_kg=low, structural_upper_kg=high, qualified_upper_kg=None)
    if not span["lower_covered"] or high is None:
        return dict(result, status="lower_outside_interval" if not span["lower_covered"] else "finite_ceiling_required")

    def evaluate(mass):
        cases = {}
        for name, center in centers.items():
            report = select_walls(**(options | dict(upper_walls_m=[stock["upper_wall_m"]],
                    forearm_walls_m=[stock["forearm_wall_m"]], target_kg=mass, required_reserve_kg=0.,
                    report_holding_torques=True)), payload_com_m=center)
            cases[name] = _scenario_case(report["candidates"][0], center)
        outputs = _joint_envelope(cases, report)
        motors = _motor_envelope(outputs, drives, ratings)
        failures = []
        nominated = {}
        for joint, rating in ratings.items():
            if not motors["joints"][joint]["passes"]:
                failures.append([joint, "baseline_motor"])
        for joint, speed in speeds.items():
            if not speed["passes"]:
                failures.append([joint, "baseline_speed"])
        for joint, name in assembly.items():
            output = outputs["joints"][joint]
            ratio, factor = parts[joint][name]
            required = output["required_nm"]
            point = _stroke_drive_choice(joint, ratio, factor, required, ratings, speeds,
                                         holding_headroom, speed_headroom)
            for key in ("holding", "speed"):
                if not point[key+"_passes"]:
                    failures.append([joint, "nominated_"+key])
            rating = part_ratings.get(joint, {}).get(name)
            if joint in part_ratings and (rating is None or required > rating):
                failures.append([joint, "gearbox_output"])
            if rating_reserve is not None:
                demand = Fraction(required) / (Fraction(ratio)*Fraction(factor))
                if ratings[joint] < minimum_holding_rating(demand, max(holding_headroom, rating_reserve)):
                    failures.append([joint, "motor_reserve"])
                if rating is None or rating < minimum_holding_rating(required, rating_reserve):
                    failures.append([joint, "gearbox_output_missing" if rating is None else "gearbox_output_reserve"])
            nominated[joint] = dict(part=name, required_output_nm=required, output_rating_nm=rating,
                    motor_required_nm=point["motor_holding_nm"], motor_rating_nm=ratings[joint],
                    witness=output["governing_witness"])
        return dict(payload_kg=mass, passes=not failures, failures=failures, nominated=nominated)

    accepted = evaluate(low)
    if not accepted["passes"]:
        return dict(result, status="anchor_fails_drive_checks", excluded=accepted)
    excluded = evaluate(high) if high != low else accepted
    if excluded["passes"]:
        return dict(result, status="structural_ceiling_qualified", qualified_upper_kg=high, qualified=excluded)
    # At fixed pose each signed holding torque is affine in mass. Absolute
    # torque ratings give intervals, so a passing anchor selects one prefix.
    for _ in range(20):
        mid = low + (high-low)/2
        if mid == low or mid == high:
            break
        point = evaluate(mid)
        if point["passes"]:
            low, accepted = mid, point
        else:
            high, excluded = mid, point
    return dict(result, status="drive_bracketed", qualified_upper_kg=low, excluded_upper_kg=high,
                qualified=accepted, excluded=excluded)


def _common_holding_reserve(fractions, missing):
    if missing:
        return dict(status="missing_output_rating", fraction=None, missing_output_joints=missing, limiting=[])
    minimum = min(fractions.values())
    # Round toward a smaller reserve so the reported value replays at equality.
    value = float(minimum)
    if value > minimum:
        value = math.nextafter(value, -math.inf)
    return dict(status="overloaded" if minimum < 0 else "rated", fraction=value,
                missing_output_joints=[], limiting=[dict(joint=joint, component=component)
                    for (joint, component), reserve in fractions.items() if reserve == minimum])


def _stroke_motor_screen(stock, options, start, end, drives, ratings, speeds, catalogs, parts, part_ratings, part_play, assembly, play_allowances, size_play, holding_headroom, speed_headroom, range_limit, rating_reserve):
    low, high = options["service_payload_range_kg"]
    directional_limits = {mode:options[f"root_{mode}_limit_pa"] for mode in ("tension", "compression")
                          if options.get(f"root_{mode}_limit_pa") is not None}
    cases, report = _stroke_load_cases(stock, options, start, end, holding=True,
                                      corners=bool(directional_limits) or range_limit is not None)
    scope = dict(report, target_kg=low, reserve_case_payload_kg=high)
    outputs = _joint_envelope(cases, scope, load_labels={"target":"service_min","reserve":"service_max"})
    motors = _motor_envelope(outputs, drives, ratings)
    if directional_limits or range_limit is not None:
        motors["service_directional_root_stress"] = _service_directional_root(cases, (low, high), directional_limits)
        if range_limit is not None:
            motors["service_directional_root_stress"]["range_limited_payload"] = _stress_range_payload_span(
                    cases, range_limit, low)
    for joint, catalog in catalogs.items():
        required = outputs["joints"][joint]["required_nm"]
        lower = _minimum_reduction(required, ratings[joint], drives[joint][1])
        upper = speeds[joint]["maximum_abs_ratio"]
        interval = _shared_reduction({joint:dict(minimum_abs_ratio=lower,maximum_abs_ratio=upper)}, [joint], catalog)
        interval.update(required_output_nm=required, speed_check=speeds[joint],
                        holding_witness=outputs["joints"][joint]["governing_witness"])
        choices = [_stroke_drive_choice(joint, ratio, drives[joint][1], required, ratings, speeds,
                                        holding_headroom, speed_headroom) for ratio in catalog]
        interval.update(candidate_demands=choices, viable_abs_ratios=[c["abs_ratio"] for c in choices if c["passes"]],
                        required_headroom=dict(holding=holding_headroom, speed=speed_headroom))
        motors["joints"][joint]["stroke_ratio_catalog"] = interval
    for joint, items in parts.items():
        output = outputs["joints"][joint]
        choices = [dict(part=name, **_stroke_drive_choice(joint, ratio, factor, output["required_nm"], ratings,
                        speeds, holding_headroom, speed_headroom)) for name,(ratio,factor) in sorted(items.items())]
        check_output = joint in part_ratings
        for choice in choices:
            rating = part_ratings.get(joint, {}).get(choice["part"])
            required = output["required_nm"]
            choice["motor_passes"] = choice["passes"]
            choice["output_holding_rating_nm"] = rating
            choice["output_holding_spare_nm"] = None if rating is None else rating-required
            choice["output_holding_passes"] = None if rating is None else required <= rating
            if check_output:
                choice["passes"] = choice["motor_passes"] and choice["output_holding_passes"] is True
            if joint in part_play:
                width = part_play[joint].get(choice["part"])
                choice["output_full_play_rad"] = width
                choice["service_with_part_play"] = None
                if width is not None:
                    choice["service_with_part_play"] = _stroke_play_interval(stock, options, start, end, {joint:width})
                choice["passes"] &= width is not None and choice["service_with_part_play"]["requested_covered"]
        motors["joints"][joint]["stroke_gearbox_parts"] = dict(candidates=choices, output_holding_check_requested=check_output,
                output_play_check_requested=joint in part_play,
                viable_parts=[c["part"] for c in choices if c["passes"]], required_output_nm=output["required_nm"],
                holding_witness=output["governing_witness"],
                required_headroom=dict(holding=holding_headroom, speed=speed_headroom))
    if assembly:
        spans = {joint:part_play[joint][name] for joint,name in assembly.items()}
        combined = _stroke_play_interval(stock, options, start, end, spans, upper_budget=True)
        axes = {}
        for joint,name in assembly.items():
            parts_report = motors["joints"][joint]["stroke_gearbox_parts"]
            item = next(i for i in parts_report["candidates"] if i["part"] == name)
            axes[joint] = item["motor_passes"] and (not parts_report["output_holding_check_requested"]
                                                    or item["output_holding_passes"] is True)
        motors["gearbox_assembly"] = dict(parts=assembly, full_spans_rad=spans, drive_checks_pass=axes,
                service_interval=combined, passes=all(axes.values()) and combined["requested_covered"])
        if rating_reserve is not None:
            sized = {}
            fractions = {}
            missing = []
            for joint, name in assembly.items():
                required = outputs["joints"][joint]["required_nm"]
                ratio, factor = parts[joint][name]
                motor_demand = Fraction(required) / (Fraction(ratio)*Fraction(factor))
                motor_min = minimum_holding_rating(motor_demand, max(holding_headroom, rating_reserve))
                output_min = minimum_holding_rating(required, rating_reserve)
                supplied = part_ratings.get(joint, {}).get(name)
                fractions[joint, "motor"] = 1 - motor_demand / Fraction(ratings[joint])
                if supplied is None:
                    missing.append(joint)
                else:
                    fractions[joint, "gearbox_output"] = 1 - Fraction(required) / Fraction(supplied)
                sized[joint] = dict(part=name, motor_reserve=max(holding_headroom, rating_reserve),
                    minimum_motor_rating_nm=motor_min, motor_upgrade_nm=max(0., motor_min-ratings[joint]),
                    minimum_gearbox_output_rating_nm=output_min,
                    gearbox_output_upgrade_nm=None if supplied is None else max(0., output_min-supplied),
                    meets_motor_rating=ratings[joint] >= motor_min,
                    meets_gearbox_output_rating=None if supplied is None else supplied >= output_min,
                    witness=outputs["joints"][joint]["governing_witness"])
            motors["gearbox_assembly"]["holding_rating_sizing"] = dict(
                    reserve=rating_reserve, joints=sized, achievable_common_reserve=_common_holding_reserve(fractions, missing))
        if play_allowances:
            actual = {j:w + play_allowances.get(j,0.) for j,w in spans.items()}
            nominal = motors["gearbox_assembly"]
            nominal["nominal_service_interval"] = combined
            nominal["nominal_passes"] = nominal["passes"]
            if actual != spans:
                combined = _stroke_play_interval(stock, options, start, end, actual, upper_budget=True)
            nominal.update(one_sided_allowances_rad=play_allowances, worst_full_spans_rad=actual,
                           service_interval=combined, passes=all(axes.values()) and combined["requested_covered"])
            spans = actual
        if size_play is not None:
            sized_axes, ceiling, additive = size_play
            key = "play_sizing" if len(sized_axes) == 1 else "common_play_sizing"
            if additive:
                key = "common_additional_allowance_sizing"
            motors["gearbox_assembly"][key] = _size_assembly_play(
                stock, options, start, end, spans, sized_axes, ceiling, combined, all(axes.values()), additive)
    motors.update(passes=all(m["passes"] for j,m in motors["joints"].items() if j in ratings),
                  service_payload_range_kg=[low,high], center_endpoints_tool_m=[start,end])
    return motors


def _size_com_travel(stock, options, origin_name, origin, delta):
    requested = options["service_payload_range_kg"]
    base = stock["service_intervals_by_scenario"][origin_name]
    def evaluate(fraction):
        return _travel_endpoint(stock, options, origin, delta, fraction)

    upper = evaluate(1.)
    if upper["covered"]:
        lower, upper = upper, None
    else:
        lower = dict(fraction=0., center_tool_m=origin, interval=base, covered=True)
        # Convexity at each allowed mass makes feasible travel from an accepted origin a prefix.
        for _ in range(16):
            mid = evaluate((lower["fraction"]+upper["fraction"])/2)
            if mid["covered"]:
                lower = mid
            else:
                upper = mid
    length = math.hypot(*delta)
    return dict(origin_scenario=origin_name, requested_service_kg=list(requested), requested_travel_vector_m=delta,
                qualified_travel_m=lower["fraction"]*length, qualified_endpoint=lower,
                first_excluded_sample=upper, bracket_width_m=(upper["fraction"]-lower["fraction"])*length if upper else 0.,
                checks=["joint_holding_torque","root_normal_stress","elastic_displacement","elastic_plus_backlash_displacement"])


def compare_scenarios(scenarios, *, export_directory=None, static_drives=None, motor_standstill_ratings=None,
                      motor_speed_checks=None, report_signed_drive_torques=False, shared_reduction_joints=None,
                      shared_reduction_candidates=None, catalog_holding_headroom=0., catalog_speed_headroom=0.,
                      catalog_backlash=None, catalog_backlash_limit_m=None, catalog_backlash_tcp_m=None,
                      catalog_backlash_orientation_limit_rad=None, catalog_backlash_pointing=None, service_com_segment=None, service_com_hull=None, service_com_travel=None, compare_com_travel=False, min_com_travel_m=None, stroke_motor_hold=False, size_stroke_holding_ratings=None, require_stroke_rating_reserve=False, size_stroke_drive_payload=False, stroke_stress_range_limit_pa=None, stroke_ratio_candidates=None, stroke_gearbox_parts=None, stroke_part_output_ratings=None, stroke_part_play=None, stroke_assembly_parts=None, require_stroke_assembly=False, size_stroke_part_play=None, size_common_stroke_play=None, stroke_play_allowances=None, size_common_play_allowance=None, **options):
    """Select one common geometry for a sequence of (name, tool-local XYZ) load cases."""
    if not 1 <= len(scenarios) <= 8:
        raise ValueError("Specify 1 to 8 named payload CoM scenarios")
    drives = _static_drives(static_drives)
    ratings = _rated_drives(motor_standstill_ratings, drives)
    if stroke_stress_range_limit_pa is not None and (min_com_travel_m is None or
            not math.isfinite(stroke_stress_range_limit_pa) or stroke_stress_range_limit_pa < 0):
        raise ValueError("Stroke stress range requires minimum CoM travel and a finite nonnegative range in Pa")
    if stroke_motor_hold and (min_com_travel_m is None or not ratings):
        raise ValueError("Stroke motor holding requires minimum CoM travel and a rated static drive")
    speeds = _drive_speed_checks(motor_speed_checks, drives)
    stroke_catalogs = {}
    for joint, value in stroke_ratio_candidates or ():
        ratio = float(value)
        if not stroke_motor_hold or joint not in ratings or joint not in speeds or not math.isfinite(ratio) or ratio < 1:
            raise ValueError("Stroke ratio candidates need stroke motor holding, a rated speed-checked drive and a finite magnitude >= 1")
        stroke_catalogs.setdefault(joint, set()).add(ratio)
    stroke_catalogs = {joint:sorted(values) for joint,values in stroke_catalogs.items()}
    parts = {}
    for joint, name, magnitude, transfer in stroke_gearbox_parts or ():
        ratio, factor = float(magnitude), float(transfer)
        if (not stroke_motor_hold or joint not in ratings or joint not in speeds or not isinstance(name,str)
                or not name.strip() or not math.isfinite(ratio) or ratio < 1 or not 0 < factor <= 1):
            raise ValueError("Stroke gearbox part requires a rated speed-checked drive, name, ratio >= 1 and blocked factor in (0,1]")
        items = parts.setdefault(joint,{})
        if name in items:
            raise ValueError("Duplicate stroke gearbox part name for the same joint")
        items[name] = (ratio,factor)
    part_ratings = {}
    for joint, name, value in stroke_part_output_ratings or ():
        rating = float(value)
        if (name not in parts.get(joint,{}) or name in part_ratings.get(joint,{})
                or not math.isfinite(rating) or rating <= 0):
            raise ValueError("Stroke output rating requires a known joint/part, one finite positive rating in N m")
        part_ratings.setdefault(joint,{})[name] = rating
    part_play = {}
    for joint, name, value in stroke_part_play or ():
        width = float(value)
        if (name not in parts.get(joint,{}) or name in part_play.get(joint,{})
                or not 0 <= width <= math.tau):
            raise ValueError("Stroke part play requires a known joint/part and one full span in [0, 2π] radians")
        part_play.setdefault(joint,{})[name] = width
    assembly = {}
    if stroke_assembly_parts is not None:
        if not 2 <= len(stroke_assembly_parts) <= 3:
            raise ValueError("Specify two or three distinct joint/part pairs for one stroke assembly")
        for joint,name in stroke_assembly_parts:
            if joint in assembly or name not in part_play.get(joint,{}):
                raise ValueError("Stroke assembly needs distinct joints and a named part with explicit play for each")
            assembly[joint] = name
    if require_stroke_rating_reserve:
        if size_stroke_holding_ratings is None:
            raise ValueError("Requiring a rating reserve needs --size-stroke-holding-ratings")
        require_stroke_assembly = True
    if size_stroke_holding_ratings is not None and (not assembly or isinstance(size_stroke_holding_ratings, bool)
            or not math.isfinite(size_stroke_holding_ratings) or not 0 <= size_stroke_holding_ratings < 1):
        raise ValueError("Sizing holding ratings needs a nominated stroke assembly and a reserve fraction in [0,1)")
    if size_stroke_drive_payload and (not assembly or stroke_stress_range_limit_pa is None):
        raise ValueError("Drive payload sizing requires a nominated stroke assembly and a stress range limit")
    play_allowances = {}
    for joint, name, raw in stroke_play_allowances or ():
        allowance = float(raw)
        if (assembly.get(joint) != name or joint in play_allowances or not 0 <= allowance <= math.tau
                or part_play[joint][name] + allowance > math.tau):
            raise ValueError("Play allowance requires one nominated joint/part, nonnegative allowance and total span <= 2π")
        play_allowances[joint] = allowance
    if size_stroke_part_play is not None:
        axis, ceiling = size_stroke_part_play
        ceiling = float(ceiling)
        if axis not in assembly or not 0 <= ceiling <= math.tau:
            raise ValueError("Stroke play sizing needs a nominated assembly joint and a full-span ceiling in [0, 2π]")
        size_stroke_part_play = ([axis],ceiling,False)
    additive = size_common_play_allowance is not None
    if additive:
        if size_common_stroke_play is not None:
            raise ValueError("Choose either absolute play sizing or additional allowance sizing")
        size_common_stroke_play = size_common_play_allowance
    if size_common_stroke_play is not None:
        if size_stroke_part_play is not None or not 3 <= len(size_common_stroke_play) <= 4:
            raise ValueError("Common stroke play needs one ceiling and two or three nominated joints, without single-axis sizing")
        ceiling, *axes = size_common_stroke_play
        ceiling = float(ceiling)
        if len(set(axes)) != len(axes) or not all(j in assembly for j in axes) or not 0 <= ceiling <= math.tau:
            raise ValueError("Common stroke play requires distinct nominated axes and a finite ceiling in [0, 2π]")
        if additive and any(part_play[j][assembly[j]] + play_allowances.get(j,0.) + ceiling > math.tau for j in axes):
            raise ValueError("Additional allowance would exceed the one-turn play domain")
        size_stroke_part_play = (axes,ceiling,additive)
    if require_stroke_assembly and not assembly:
        raise ValueError("Required stroke assembly needs an explicit set of nominated parts")
    if shared_reduction_joints is not None and (len(shared_reduction_joints) < 2
            or len(set(shared_reduction_joints)) != len(shared_reduction_joints)
            or any(j not in ratings or j not in speeds for j in shared_reduction_joints)):
        raise ValueError("Shared reduction requires at least two distinct joints with motor holding and speed ratings")
    for fraction in (catalog_holding_headroom, catalog_speed_headroom):
        if isinstance(fraction, bool) or not math.isfinite(fraction) or not 0 <= fraction <= 1:
            raise ValueError("Catalog motor headroom must be a finite fraction from 0 to 1")
    if (catalog_holding_headroom or catalog_speed_headroom) and shared_reduction_candidates is None and not (stroke_catalogs or parts):
        raise ValueError("Catalog motor headroom requires discrete shared or stroke reduction candidates")
    if shared_reduction_candidates is not None:
        if (not shared_reduction_joints or not shared_reduction_candidates or any(
                isinstance(r, bool) or not isinstance(r, (int, float)) or not math.isfinite(r) or r < 1
                for r in shared_reduction_candidates)):
            raise ValueError("Supply shared reduction joints and a nonempty catalog of finite ratio magnitudes >= 1")
        shared_reduction_candidates = sorted(set(shared_reduction_candidates))
    if ratings:
        options["report_holding_torques"] = True
    centers = {}
    for name, xyz in scenarios:
        if not isinstance(name, str) or not name.strip() or name in centers:
            raise ValueError("Supply unique nonempty scenario names")
        if (not isinstance(xyz, (tuple, list)) or len(xyz) != 3
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in xyz)):
            raise ValueError("Each payload CoM needs three finite coordinates in metres")
        centers[name] = list(xyz)

    if service_com_segment is not None:
        if (options.get("service_payload_range_kg") is None or len(service_com_segment) != 2
                or any(name not in centers for name in service_com_segment)
                or centers[service_com_segment[0]] == centers[service_com_segment[1]]):
            raise ValueError("Service CoM segment requires a service payload range and two distinct named center locations")

    if (compare_com_travel or min_com_travel_m is not None) and service_com_travel is None:
        raise ValueError("Stock travel comparison requires a service CoM travel vector")
    if service_com_travel is not None:
        if (options.get("service_payload_range_kg") is None or len(service_com_travel) != 4
                or service_com_travel[0] not in centers):
            raise ValueError("Service CoM travel requires a service payload range and a named starting scenario plus XYZ travel")
        origin_name = service_com_travel[0]
        delta = [float(v) for v in service_com_travel[1:]]
        if (not 0 < math.hypot(*delta) < math.inf or
                not all(math.isfinite(x+d) for x,d in zip(centers[origin_name],delta))):
            raise ValueError("Service CoM travel requires a nonzero finite displacement vector and finite endpoint")

    if min_com_travel_m is not None and (type(min_com_travel_m) not in (int,float)
            or not 0 <= min_com_travel_m <= math.hypot(*delta)):
        raise ValueError("Minimum CoM travel must be finite and within the requested travel vector length")

    regions = {}
    if service_com_segment is not None:
        regions["service_com_segment"] = service_com_segment
    if service_com_hull is not None:
        if (options.get("service_payload_range_kg") is None or not 3 <= len(service_com_hull) <= 8
                or any(name not in centers for name in service_com_hull)
                or len({tuple(centers[name]) for name in service_com_hull}) != len(service_com_hull)):
            raise ValueError("Service CoM hull requires a service payload range and 3 to 8 distinct named center locations")
        dimension = _hull_dimension([centers[name] for name in service_com_hull])
        if dimension < 2:
            raise ValueError("Service CoM hull requires at least three noncollinear centers")
        regions["service_com_hull"] = service_com_hull

    candidates = {}
    margins = {}
    for name, xyz in centers.items():
        report = select_walls(**options, payload_com_m=xyz)
        for row, summary in zip(report["candidates"], report["tradeoffs"], strict=True):
            gauges = (row["upper_wall_m"], row["forearm_wall_m"])
            item = candidates.setdefault(gauges, dict(upper_wall_m=gauges[0], forearm_wall_m=gauges[1],
                    arm_link_mass_kg=row["arm_link_mass_kg"], failed_scenarios={}, worst_displacement_m=None))
            if options.get("service_payload_range_kg") is not None:
                item.setdefault("service_intervals_by_scenario", {})[name] = row["wall_endpoint_elastic_play_payload_interval"]
            if report["selection_objective"] == "max-symmetric-payload":
                tol = row["payload_tolerance"]
                if tol is None:
                    item["payload_tolerance"] = None
                elif "payload_tolerance" not in item or (item["payload_tolerance"] is not None
                        and tol["symmetric_tolerance_kg"] < item["payload_tolerance"]["symmetric_tolerance_kg"]):
                    item["payload_tolerance"] = dict(**tol, scenario=name, payload_com_m=xyz)
            if row["passes"]:
                _update_structural_margins(margins.setdefault(gauges, {}), row, report, name, xyz)
            else:
                item["failed_scenarios"][name] = summary["findings"]
            if ratings:
                case = _scenario_case(row, xyz)
                envelope = _joint_envelope({name: case}, report)
                motors = _motor_envelope(envelope, drives, ratings)["joints"]
                for joint, limit in ratings.items():
                    motor = motors[joint]
                    if report_signed_drive_torques:
                        signed = item.setdefault("signed_output_torques_nm", {}).setdefault(joint, {})
                        point = envelope["joints"][joint]
                        for key, sign in (("min",-1), ("max",1)):
                            value = point[key+"_nm"]
                            if key not in signed or sign * value > sign * signed[key]:
                                signed[key] = value
                                signed[key+"_witness"] = point[key+"_witness"]
                    gear = item.setdefault("minimum_reductions", {})
                    required = envelope["joints"][joint]["required_nm"]
                    if joint not in gear or required > gear[joint]["required_joint_nm"]:
                        gear[joint] = dict(required_joint_nm=required,
                                minimum_abs_ratio=_minimum_reduction(required, limit, drives[joint][1]),
                                governing_witness=motor["governing_witness"])
                    if not motor["passes"]:
                        item["failed_scenarios"].setdefault(name, []).append(dict(
                            check="motor_continuous_standstill", kind="over_limit", joint=joint,
                            required_nm=motor["required_nm"], rating_nm=limit, spare_nm=motor["spare_nm"],
                            witness=motor["governing_witness"]))
            point = displacement_point(row, report["target_kg"], report.get("required_reserve_kg", 0.))
            if item["worst_displacement_m"] is None or point["worst_displacement_m"] > item["worst_displacement_m"]:
                item.update(worst_displacement_m=point["worst_displacement_m"],
                            displacement_witness=dict(scenario=name, payload_com_m=xyz, **point["witness"]))
    objective = report["selection_objective"]
    backlash = _catalog_play(catalog_backlash, catalog_backlash_limit_m, shared_reduction_candidates,
                             shared_reduction_joints, report["poses_rad"], catalog_backlash_tcp_m,
                             catalog_backlash_orientation_limit_rad, catalog_backlash_pointing)
    failed_speeds = [joint for joint, check in speeds.items() if not check["passes"]]
    if speeds:
        for row in candidates.values():
            row["failed_drive_speeds"] = failed_speeds
            intervals = {}
            for joint, speed in speeds.items():
                lower = row.get("minimum_reductions", {}).get(joint, {}).get("minimum_abs_ratio", 1.)
                upper = speed["maximum_abs_ratio"]
                intervals[joint] = dict(minimum_abs_ratio=lower, maximum_abs_ratio=upper,
                                        feasible=lower is not None and (upper is None or lower <= upper))
            row["reduction_intervals"] = intervals
            if shared_reduction_joints is not None:
                span = _shared_reduction(intervals, shared_reduction_joints, shared_reduction_candidates)
                row["shared_reduction_interval"] = span
                if shared_reduction_candidates is not None:
                    span["candidate_drive_demands"] = [_catalog_drive_demands(
                        ratio, shared_reduction_joints, row, drives, ratings, speeds,
                        catalog_holding_headroom, catalog_speed_headroom) for ratio in shared_reduction_candidates]
                    if catalog_holding_headroom or catalog_speed_headroom:
                        span["catalog_headroom"] = dict(holding=catalog_holding_headroom, speed=catalog_speed_headroom)
                    if backlash:
                        for demand in span["candidate_drive_demands"]:
                            sweep = backlash[demand["abs_ratio"]]
                            field = "tcp_backlash" if any(sweep["tcp_tool_local_m"]) else "tool_origin_backlash"
                            demand[field] = sweep
                            demand["passes"] = demand["passes"] and sweep["verdict"] == "bounded_within_limit"
                            for check in ("frame_orientation", "axis_pointing"):
                                if check in sweep:
                                    demand["passes"] &= sweep[check]["verdict"] == "bounded_within_limit"
                    if backlash or catalog_holding_headroom or catalog_speed_headroom:
                        span["viable_abs_ratios"] = [c["abs_ratio"] for c in span["candidate_drive_demands"] if c["passes"]]
    requested = options.get("service_payload_range_kg")
    if requested is not None:
        for row in candidates.values():
            row["common_service_interval"] = _common_service_interval(row["service_intervals_by_scenario"], centers, requested)
            for key, names in regions.items():
                spans = {name:row["service_intervals_by_scenario"][name] for name in names}
                region = dict(requested_kg=list(requested), interval=_common_service_interval(spans, centers, requested),
                              checks=["joint_holding_torque", "root_normal_stress", "elastic_displacement",
                                      "elastic_plus_backlash_displacement"])
                if key == "service_com_hull":
                    region.update(generators_tool_m={n:centers[n] for n in names}, affine_dimension=dimension)
                else:
                    region["endpoints"] = list(names)
                row[key] = region
    common = [row for row in candidates.values() if not row["failed_scenarios"]
              and not failed_speeds and (objective != "max-symmetric-payload" or row["payload_tolerance"] is not None)]

    if min_com_travel_m is not None:
        fraction = min_com_travel_m / math.hypot(*delta)
        for stock in (candidates.values() if stroke_catalogs or parts else common):
            endpoint = _travel_endpoint(stock, options, centers[origin_name], delta, fraction)
            stock["required_com_travel"] = dict(minimum_m=min_com_travel_m, origin_scenario=origin_name,
                                                requested_kg=list(requested), endpoint=endpoint)
            gate = stock["required_com_travel"]
            origin_span = stock["service_intervals_by_scenario"][origin_name]
            gate["origin_covered"] = (origin_span["feasible"] and origin_span["min_payload_kg"] <= requested[0]
                    and (origin_span["max_payload_kg"] is None or requested[1] <= origin_span["max_payload_kg"]))
            gate["passes"] = gate["origin_covered"] and endpoint["covered"]
            if stroke_motor_hold:
                gate["motor_holding"] = _stroke_motor_screen(stock, options, centers[origin_name],
                                                            endpoint["center_tool_m"], drives, ratings, speeds, stroke_catalogs, parts, part_ratings, part_play, assembly, play_allowances, size_stroke_part_play,
                                                            catalog_holding_headroom, catalog_speed_headroom, stroke_stress_range_limit_pa, size_stroke_holding_ratings)
                gate["passes"] &= gate["motor_holding"]["passes"]
            if stroke_stress_range_limit_pa is not None:
                if stroke_motor_hold:
                    service = gate["motor_holding"]["service_directional_root_stress"]
                else:
                    cases, _ = _stroke_load_cases(stock, options, centers[origin_name], endpoint["center_tool_m"],
                                                  holding=False, corners=True)
                    service = _service_directional_root(cases, requested, {})
                    service["range_limited_payload"] = _stress_range_payload_span(cases, stroke_stress_range_limit_pa, requested[0])
                peak = service["maximum_corner_stress_range"]
                spare = stroke_stress_range_limit_pa - peak["range_pa"]
                gate["root_stress_range"] = dict(limit_pa=stroke_stress_range_limit_pa, headroom_pa=spare,
                                                 passes=spare >= 0., witness=peak,
                                                 range_limited_payload=service["range_limited_payload"])
                centers_at_stroke = {"stroke_start":centers[origin_name], "stroke_end":endpoint["center_tool_m"]}
                baseline = _common_service_interval({"stroke_start":origin_span, "stroke_end":endpoint["interval"]},
                                                    centers_at_stroke, requested)
                intervals = {"baseline":baseline}
                combined = dict(baseline=_anchored_service_span(requested, service["range_limited_payload"], intervals))
                if assembly:
                    intervals["gearbox_assembly"] = gate["motor_holding"]["gearbox_assembly"]["service_interval"]
                    combined["baseline_and_gearbox_assembly"] = _anchored_service_span(
                        requested, service["range_limited_payload"], intervals)
                if size_stroke_drive_payload:
                    gate["drive_payload_sizing"] = _size_drive_payload(stock, options, centers_at_stroke,
                            combined["baseline_and_gearbox_assembly"], drives, ratings, speeds, parts,
                            part_ratings, assembly, catalog_holding_headroom, catalog_speed_headroom,
                            size_stroke_holding_ratings if require_stroke_rating_reserve else None)
                gate["root_stress_range"]["continuous_service"] = combined
                gate["passes"] &= spare >= 0.
            if require_stroke_assembly:
                gate["baseline_stroke_passes"] = gate["passes"]
                gate["assembly_passes"] = gate["motor_holding"]["gearbox_assembly"]["passes"]
                gate["passes"] = gate["baseline_stroke_passes"] and gate["assembly_passes"]
                if require_stroke_rating_reserve:
                    rows = gate["motor_holding"]["gearbox_assembly"]["holding_rating_sizing"]["joints"]
                    failures = []
                    for joint, row in rows.items():
                        if not row["meets_motor_rating"]:
                            failures.append([joint, "motor_reserve"])
                        if row["meets_gearbox_output_rating"] is not True:
                            reason = "gearbox_output_missing" if row["meets_gearbox_output_rating"] is None else "gearbox_output_reserve"
                            failures.append([joint, reason])
                    gate["holding_rating_reserve"] = dict(reserve=size_stroke_holding_ratings, passes=not failures, failures=failures)
                    gate["passes"] &= not failures
        common = [stock for stock in common if stock["required_com_travel"]["passes"]]

    selected = select_common_stock(common, objective)
    if selected is not None:
        selected["structural_margins"] = margins[selected["upper_wall_m"], selected["forearm_wall_m"]]
    scope = {k: v for k, v in report.items() if k not in (
        "selected", "candidates", "tradeoffs", "mass_displacement_frontier", "qualified_by_mass",
        "selection_result", "payload_com_m", "link_mass_budget", "service_payload_headroom_frontier")}
    if require_stroke_assembly:
        scope["required_stroke_assembly"] = dict(parts=assembly, mode="additional_to_configured_baseline")
    if require_stroke_rating_reserve:
        scope["required_stroke_rating_reserve"] = size_stroke_holding_ratings
    if options.get("link_mass_budget_kg") is not None:
        scope["link_mass_budget_kg"] = options["link_mass_budget_kg"]
    if ratings:
        scope["rated_static_drives"] = {joint:dict(signed_reduction=drives[joint][0],
                static_torque_factor=drives[joint][1], continuous_standstill_rating_nm=rating)
                for joint, rating in ratings.items()}
    if speeds:
        scope["drive_speed_checks"] = speeds
    result = dict(scenarios=centers, scope=scope, selected=selected, common_count=len(common),
                  candidates=list(candidates.values()))
    if additive:
        points = []
        for stock in common:
            assembly_record = stock["required_com_travel"]["motor_holding"]["gearbox_assembly"]
            sizing = assembly_record["common_additional_allowance_sizing"]
            allowance = sizing["qualified_additional_allowance_rad"]
            if allowance is not None:
                point = {k:stock[k] for k in ("upper_wall_m","forearm_wall_m","arm_link_mass_kg")}
                points.append(dict(**point, qualified_additional_allowance_rad=allowance,
                        excluded_additional_allowance_rad=sizing["excluded_additional_allowance_rad"],
                        status=sizing["status"], upper_payload_witness=sizing["qualified_interval"]["upper_witness"]))
        result["mass_allowance_frontier"] = _mass_frontier(points, lambda p:-p["qualified_additional_allowance_rad"])
    if compare_com_travel:
        points = []
        for stock in common:
            travel = _size_com_travel(stock, options, origin_name, centers[origin_name], delta)
            stock["service_com_travel"] = travel
            point = {key:stock[key] for key in ("upper_wall_m","forearm_wall_m","arm_link_mass_kg")}
            points.append(dict(**point, qualified_travel_m=travel["qualified_travel_m"],
                               bracket_width_m=travel["bracket_width_m"],
                               full_travel_covered=travel["first_excluded_sample"] is None))
        result["mass_travel_frontier"] = _mass_frontier(points, lambda p:-p["qualified_travel_m"])
    if selected is not None:
        # Replay only the chosen gauges; each case must describe the same stock.
        gauges = dict(upper_walls_m=[selected["upper_wall_m"]], forearm_walls_m=[selected["forearm_wall_m"]])
        cases = {}
        for name, xyz in centers.items():
            replay = select_walls(**(options | gauges | {"report_holding_torques":True}), payload_com_m=xyz)
            row = replay["selected"]
            if row is None:
                raise ValueError(f"Selected stock no longer qualifies in scenario {name!r}")
            cases[name] = _scenario_case(row, xyz)
            if "paired_structural_qualification" in row:
                cases[name]["paired_structural_qualification"] = row["paired_structural_qualification"]
        if service_com_travel is not None and not compare_com_travel:
            selected["service_com_travel"] = _size_com_travel(selected, options, origin_name, centers[origin_name], delta)
        selected["holding_torque_envelope"] = _joint_envelope(cases, scope)
        if drives:
            selected["motor_holding_torque_envelope"] = _motor_envelope(selected["holding_torque_envelope"], drives, ratings)
    if export_directory is not None and selected is not None:
        from .wall_export import export_selected
        stock = {k:selected[k] for k in ("upper_wall_m", "forearm_wall_m", "arm_link_mass_kg")}
        handoff = dict(**stock, passes=True, scenario_qualification=dict(scope=scope, cases=cases,
                       structural_margins=selected["structural_margins"],
                       holding_torque_envelope=selected["holding_torque_envelope"],
                       worst_displacement_m=selected["worst_displacement_m"],
                       displacement_witness=selected["displacement_witness"]))
        if requested is not None:
            handoff["scenario_qualification"]["common_service_interval"] = selected["common_service_interval"]
        if service_com_travel is not None:
            handoff["scenario_qualification"]["service_com_travel"] = selected["service_com_travel"]
        if min_com_travel_m is not None:
            handoff["scenario_qualification"]["required_com_travel"] = selected["required_com_travel"]
        for key in regions:
            handoff["scenario_qualification"][key] = selected[key]
        if speeds:
            handoff["scenario_qualification"]["reduction_intervals"] = selected["reduction_intervals"]
        if ratings:
            handoff["scenario_qualification"]["minimum_reductions"] = selected["minimum_reductions"]
        if drives:
            handoff["scenario_qualification"]["motor_holding_torque_envelope"] = selected["motor_holding_torque_envelope"]
        if objective == "max-symmetric-payload":
            handoff["selection_result"] = dict(**stock, objective=objective, **selected["payload_tolerance"])
        if objective == "min-worst-displacement":
            handoff["selection_result"] = dict(**stock, worst_displacement_m=selected["worst_displacement_m"],
                                               witness=selected["displacement_witness"])
        export_selected(handoff, export_directory)
        result["export_directory"] = str(export_directory)
    return result


def add_scenario_arguments(parser):
    add_static_arguments(parser)
    parser.add_argument("--scenario", action="append", required=True, nargs=4, metavar=("NAME", "X", "Y", "Z"),
                        help="Named payload center in tool-local metres, repeat up to eight times")


def parse_scenario_arguments(args):
    if args.waypoints:
        args.waypoints = load_waypoints(args.waypoints)
    return [(name, [float(x), float(y), float(z)]) for name, x, y, z in vars(args).pop("scenario")]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_scenario_arguments(parser)
    parser.add_argument("--stroke-play-allowance-rad", dest="stroke_play_allowances", nargs=3, action="append",
                        metavar=("JOINT","PART","PLUS_RAD"), help="One-sided additional full-span manufacturing allowance for a nominated gearbox")
    parser.add_argument("--size-common-play-allowance", nargs="+", metavar="VALUE",
                        help="Search an additional allowance ceiling in radians on top of existing upper spans for two or three named axes")
    parser.add_argument("--size-common-stroke-play", nargs="+", metavar="VALUE",
                        help="Maximum full span in radians followed by two or three named assembly joints to size equally")
    parser.add_argument("--size-stroke-part-play", nargs=2, metavar=("JOINT","MAX_RAD"),
                        help="Bracket one assembly joint's allowable full play with other spans fixed")
    parser.add_argument("--require-stroke-rating-reserve", action="store_true",
                        help="Require the nominated assembly and both motor and gearbox reserve ratings for every nominated joint")
    parser.add_argument("--size-stroke-holding-ratings", type=float, metavar="RESERVE",
                        help="Size nominated motor and gearbox output holding ratings for fractional unused capacity")
    parser.add_argument("--size-stroke-drive-payload", action="store_true",
                        help="Bracket the holding-drive-qualified upper mass under the finite assembly-inclusive stroke ceiling")
    parser.add_argument("--stroke-stress-range-limit-pa", type=float,
                        help="Maximum root normal stress range at a single corner across the service masses in Pa")
    parser.add_argument("--require-stroke-assembly", action="store_true",
                        help="Require the nominated assembly as well as the configured baseline when selecting stock")
    parser.add_argument("--stroke-assembly-part", dest="stroke_assembly_parts", action="append", nargs=2,
                        metavar=("JOINT","PART"), help="Nominate a named part on each of two or three axes for a simultaneous stroke replay")
    parser.add_argument("--stroke-part-play-rad", dest="stroke_part_play", action="append", nargs=3,
                        metavar=("JOINT","PART","FULL_SPAN_RAD"), help="Replay the mandatory service stroke with this part's centered full output play")
    parser.add_argument("--stroke-part-output-rating-nm", dest="stroke_part_output_ratings", action="append", nargs=3,
                        metavar=("JOINT","PART","NM"), help="Available symmetric static gearbox output torque for a named part")
    parser.add_argument("--stroke-gearbox-part", dest="stroke_gearbox_parts", action="append", nargs=4,
                        metavar=("JOINT","PART","MAGNITUDE","BLOCKED_FACTOR"),
                        help="Compare a named stroke gearbox with its own blocked torque transfer factor")
    parser.add_argument("--stroke-ratio-candidate", dest="stroke_ratio_candidates", action="append", nargs=2,
                        metavar=("JOINT","MAGNITUDE"), help="Compare a gearbox ratio against stroke holding torque and kinematic speed")
    parser.add_argument("--stroke-motor-hold", action="store_true",
                        help="Require rated motor holding torque over the mandatory CoM stroke and service payload range")
    parser.add_argument("--min-com-travel-m", type=float, help="Require this stroke along the service travel vector during stock selection")
    parser.add_argument("--compare-com-travel", action="store_true",
                        help="Compare certified travel against nominal mass for all qualifying stock pairs")
    parser.add_argument("--service-com-travel", nargs=4, metavar=("ORIGIN","DX","DY","DZ"),
                        help="Bracket allowable movement of payload center on selected stock, in tool-local metres")
    parser.add_argument("--service-com-hull", nargs="+", metavar="CENTER",
                        help="Qualify the four static service checks throughout the named tool-local convex hull")
    parser.add_argument("--service-com-segment", nargs=2, metavar=("START","END"),
                        help="Certify the service interval checks along the straight tool-local segment between two named load centers")
    parser.add_argument("--shared-reduction-joints", nargs="+", metavar="JOINT",
                        help="Report a common ratio magnitude interval across these rated and speed-checked axes")
    parser.add_argument("--catalog-holding-headroom", type=float, default=0.,
                        help="Fraction of each motor holding rating kept unused when screening catalog ratios")
    parser.add_argument("--catalog-speed-headroom", type=float, default=0.,
                        help="Fraction of each motor speed rating kept unused when screening catalog ratios")
    parser.add_argument("--catalog-backlash", action="append", nargs=3, metavar=("RATIO", "JOINT", "SPAN_RAD"),
                        help="Total output play for each candidate ratio and shared joint")
    parser.add_argument("--catalog-backlash-limit-m", type=float,
                        help="Maximum TCP displacement from centered joint play at the sampled poses")
    parser.add_argument("--catalog-backlash-pointing", type=float, nargs=4, metavar=("X","Y","Z","LIMIT_RAD"),
                        help="Tool-local direction and its angular allowance under joint play")
    parser.add_argument("--catalog-backlash-orientation-limit-rad", type=float,
                        help="Additional full-frame angular error allowance under joint play (radians)")
    parser.add_argument("--catalog-backlash-tcp-m", type=float, nargs=3, metavar=("X", "Y", "Z"),
                        help="Tool-local coordinates of the backlash measurement point, in metres (default: tool origin)")
    parser.add_argument("--shared-reduction-candidates", nargs="+", type=float, metavar="MAGNITUDE",
                        help="Return every listed ratio magnitude within the common interval")
    parser.add_argument("--static-drive", dest="static_drives", action="append", nargs=3,
                        metavar=("JOINT", "SIGNED_RATIO", "STATIC_FACTOR"),
                        help="Estimate motor shaft torque at standstill for this joint; repeat per modeled drive")
    parser.add_argument("--motor-standstill-rating-nm", dest="motor_standstill_ratings", action="append", nargs=2,
                        metavar=("JOINT", "NM"), help="Continuous motor holding torque for a modeled drive; gates selection")
    parser.add_argument("--drive-speed-rad-s", dest="motor_speed_checks", action="append", nargs=3,
                        metavar=("JOINT", "REQUIRED_JOINT_SPEED", "MOTOR_LIMIT"),
                        help="Screen the modeled ratio against the required joint speed and motor speed limit (rad/s)")
    parser.add_argument("--export-selected", metavar="NEW_DIR",
                        help="Write STEP, URDF and qualification for the stock common to every scenario")
    args = parser.parse_args()
    try:
        cases = parse_scenario_arguments(args)
        directory = vars(args).pop("export_selected")
        result = compare_scenarios(cases, export_directory=directory, **vars(args))
        print(json.dumps(result, indent=2, allow_nan=False))
        if directory is not None and result["selected"] is None:
            parser.exit(2, "No common qualifying design. No bundle written.\n")
    except (ValueError, OSError, OverflowError, ModuleNotFoundError) as exc:
        parser.error(str(exc))
