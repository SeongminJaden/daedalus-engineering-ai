"""Screen named motor/gear combinations against one stock candidate's six output ratings."""
import argparse
import csv
from fractions import Fraction
import json
import math
from pathlib import Path

from .spec import ManipulatorSpec
from .wall_sizing import minimum_holding_rating


_DIMENSIONS = ("outer_height_m", "outer_width_m", "nominal_wall_m")


def read_candidate(path, layout, length_change_m, profile_m):
    """Load a specific candidate, including a rejected stock with assessed rating witnesses."""
    path = Path(path)
    matches = []
    with path.open(encoding="utf-8", newline="") as stream:
        if path.suffix.lower() == ".csv":
            for row in csv.DictReader(stream):
                if row["layout"] != layout or not row["outer_height_m"]:
                    continue
                if float(row["length_change_m"]) == length_change_m and tuple(float(row[k]) for k in _DIMENSIONS) == tuple(profile_m):
                    matches.append(json.loads(row["startup_rating_sizing_json"]))
        else:
            for group in json.load(stream)["comparisons"]:
                if group["layout"] != layout or group["length_change_m"] != length_change_m:
                    continue
                for row in group["candidates"]:
                    if tuple(row[k] for k in _DIMENSIONS) == tuple(profile_m):
                        matches.append(row["required_startup_ratings_by_joint"])
    if not matches:
        raise ValueError("No candidate matches the specified layout, length change and dimensions")
    if any(record != matches[0] for record in matches[1:]):
        raise ValueError("Matching candidate rows disagree on the sizing record")
    return matches[0]


def _number(value, name, *, positive=False):
    if (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            or value < 0 or (positive and value == 0)):
        raise ValueError(f"{name} must be finite and {'positive' if positive else 'nonnegative'}")
    return Fraction(value)


def _fields(record, required, optional=()):
    if not isinstance(record, dict) or set(required)-record.keys() or record.keys()-set(required)-set(optional):
        raise ValueError(f"Expected fields {', '.join(required)}. Optional fields: {', '.join(optional)}")


def _running_points(settings):
    if "running_points" not in settings:
        return {}
    rows = settings["running_points"]
    if not isinstance(rows,list) or not rows:
        raise ValueError("running_points requires a nonempty list of named operating points")
    points = {}
    for row in rows:
        _fields(row,("name","output_torque_nm","output_speed_rad_s"))
        name = row["name"]
        if not isinstance(name,str) or not name.strip() or name in points:
            raise ValueError("Supply a distinct name for each running point")
        points[name] = (_number(row["output_torque_nm"],"output_torque_nm"),
                        _number(row["output_speed_rad_s"],"output_speed_rad_s",positive=True))
    return points


def _running_curve(part):
    if "motor_running_curve" not in part:
        return []
    rows = part["motor_running_curve"]
    if not isinstance(rows,list) or len(rows)<2:
        raise ValueError("motor_running_curve requires at least two speed/torque knots")
    curve = []
    for pair in rows:
        if not isinstance(pair,(list,tuple)) or len(pair)!=2:
            raise ValueError("Each running curve knot requires speed and torque")
        speed,torque = (_number(pair[0],"curve speed"),_number(pair[1],"curve torque"))
        if curve and speed<=curve[-1][0]:
            raise ValueError("Running curve speeds must strictly increase")
        curve.append((speed,torque))
    return curve


def _screen_running(part,points,ratio,gearbox_rating,motor_speed):
    curve = _running_curve(part)
    efficiency = None
    if "running_transfer_efficiency" in part:
        efficiency = _number(part["running_transfer_efficiency"],"running_transfer_efficiency",positive=True)
        if efficiency>1:
            raise ValueError("Running transfer efficiency must be at most one")
    results = {}
    for name,(output_torque,output_speed) in points.items():
        speed = output_speed*ratio
        demand = output_torque/(ratio*efficiency) if efficiency is not None else None
        available = None
        for (left,a),(right,b) in zip(curve,curve[1:]):
            if left<=speed<=right:
                available = a+(b-a)*(speed-left)/(right-left)
                break
        failures = []
        if not curve:
            failures.append("missing_curve")
        elif available is None:
            failures.append("outside_curve")
        if demand is None:
            failures.append("missing_running_efficiency")
        elif available is not None and demand>available:
            failures.append("motor_running_torque")
        if speed>motor_speed:
            failures.append("motor_speed")
        if output_torque>gearbox_rating:
            failures.append("gearbox_output_torque")
        if "output_speed_rating_rad_s" in part and output_speed>_number(part["output_speed_rating_rad_s"],"output_speed_rating_rad_s"):
            failures.append("gearbox_output_speed")
        # Round the displayed available rating toward the conservative side.
        rating = float(available) if available is not None else None
        if rating is not None and rating>available:
            rating = math.nextafter(rating,0.)
        results[name] = dict(passes=not failures,failures=failures,output_torque_nm=float(output_torque),
                             output_speed_rad_s=float(output_speed),required_motor_speed_rad_s=minimum_holding_rating(speed,0.),
                             required_motor_torque_nm=minimum_holding_rating(demand,0.) if demand is not None else None,
                             available_motor_torque_nm=rating,
                             torque_headroom_nm=float(available-demand) if available is not None and demand is not None else None,
                             motor_curve_output_headroom_nm=float(available*ratio*efficiency-output_torque)
                                 if available is not None and efficiency is not None else None)
    return results


def _duration(value,name,*,positive=False):
    _number(value,name,positive=positive)
    return Fraction(str(value))


def _report_time(value):
    """Round up on the decimal grid used when JSON durations are read again."""
    result = float(value)
    if Fraction(str(result))<value:
        result = math.nextafter(result,math.inf)
    if not math.isfinite(result):
        raise ValueError("Required cycle duration exceeds the finite numeric range")
    return result


def _read_duty(settings,points):
    if "duty_cycle" not in settings:
        return None
    cycle = settings["duty_cycle"]
    _fields(cycle,(),("running_s","hold","unloaded_dwell_s"))
    running = cycle.get("running_s",{})
    if not isinstance(running,dict) or not set(running)<=points.keys():
        raise ValueError("duty_cycle.running_s must reference named running_points on the same axis")
    durations = {name:_duration(duration,"running duration") for name,duration in running.items()}
    hold_s = hold_nm = Fraction(0)
    if "hold" in cycle:
        hold = cycle["hold"]
        _fields(hold,("duration_s","output_torque_nm"))
        hold_s = _duration(hold["duration_s"],"hold duration")
        hold_nm = _number(hold["output_torque_nm"],"hold output torque")
    dwell = _duration(cycle.get("unloaded_dwell_s",0),"unloaded dwell")
    total = sum(durations.values())+hold_s+dwell
    if not total:
        raise ValueError("The duty cycle must have a positive duration")
    return durations,hold_s,hold_nm,dwell,total


def _screen_duty(part,duty,points,ratio,blocked_factor,gearbox_rating,motor_peak):
    # This helper rounds an exact squared bound up to a binary64 square root.
    from .startup_torque import _speed_bound
    durations,hold_s,hold_nm,dwell,total = duty
    hold_motor = hold_nm/(ratio*blocked_factor)
    integral = hold_s*hold_motor**2
    segments = {}
    complete = True
    for name,duration in durations.items():
        efficiency = part.get("running_transfer_efficiency")
        torque = points[name][0]/(ratio*Fraction(efficiency)) if efficiency is not None else None
        segments[name] = dict(duration_s=float(duration),motor_torque_nm=minimum_holding_rating(torque,0.) if torque is not None else None)
        if duration and torque is None:
            complete = False
        elif torque is not None:
            integral += duration*torque**2
    rating = part.get("motor_continuous_torque_nm")
    if rating is not None:
        rating = _number(rating,"motor_continuous_torque_nm")
    mean_square = integral/total if complete else None
    rms = _speed_bound(mean_square,lower=True) if complete else None
    if rms is not None and not math.isfinite(rms):
        raise ValueError("RMS torque exceeds the finite numeric range")
    thermal_pass = mean_square<=rating**2 if rating is not None and complete else None
    failures = []
    if rating is None:
        failures.append("missing_continuous_torque_rating")
    if not complete:
        failures.append("missing_running_torque")
    if thermal_pass is False:
        failures.append("continuous_motor_torque")
    if hold_s and hold_nm>gearbox_rating:
        failures.append("hold_gearbox_output_torque")
    if hold_s and hold_motor>motor_peak:
        failures.append("hold_motor_torque")
    report = dict(passes=not failures,failures=failures,duration_s=float(total),running=segments,
                hold_duration_s=float(hold_s),hold_output_torque_nm=float(hold_nm),
                hold_motor_torque_nm=minimum_holding_rating(hold_motor,0.),unloaded_dwell_s=float(dwell),
                rms_motor_torque_nm=rms,motor_continuous_torque_nm=float(rating) if rating is not None else None,
                rms_passes=thermal_pass,rms_headroom_nm=float(rating)-rms if rating is not None and complete else None)
    minimum_period = None
    if rating is not None and complete:
        if integral==0:
            minimum_period = total
        elif rating:
            minimum_period = max(total,integral/rating**2)
    return report,minimum_period,integral if complete else None



def _screen_part(part, target, speed, allowed, acceleration, points, duty, timing):
    required = ("name","ratio","output_torque_rating_nm","motor_torque_rating_nm","motor_max_speed_rad_s","blocked_output_transfer_factor")
    _fields(part,required,("input_inertia_kg_m2","output_speed_rating_rad_s","running_transfer_efficiency","motor_running_curve","motor_continuous_torque_nm","unit_cost","available"))
    if "available" in part and type(part["available"]) is not bool:
        raise ValueError("Drive availability must be true or false")
    if part.get("unit_cost") is not None:
        _number(part["unit_cost"],"unit_cost")
    name = part["name"]
    if not isinstance(name,str) or not name.strip():
        raise ValueError("Each drive needs a nonempty name")
    ratio = _number(part["ratio"],"ratio",positive=True)
    transfer = _number(part["blocked_output_transfer_factor"],"blocked_output_transfer_factor",positive=True)
    if transfer > 1:
        raise ValueError("Blocked output transfer factor must be at most one")
    gearbox_rating = _number(part["output_torque_rating_nm"],"output_torque_rating_nm")
    motor_rating = _number(part["motor_torque_rating_nm"],"motor_torque_rating_nm")
    motor_speed = _number(part["motor_max_speed_rad_s"],"motor_max_speed_rad_s")
    if ("input_inertia_kg_m2" in part) != (acceleration is not None):
        raise ValueError("Input inertia on each drive and a joint acceleration bound must be supplied together")
    rotor = (_number(part["input_inertia_kg_m2"],"input_inertia_kg_m2")*ratio*acceleration
             if acceleration is not None else Fraction(0))
    shaft_torque = target/(ratio*transfer) + rotor
    shaft_speed = ratio*speed
    checks = dict(compatible_ratio=allowed is None or ratio in allowed, gearbox_output_torque=gearbox_rating>=target,
                  motor_startup_torque=motor_rating>=shaft_torque, motor_speed=motor_speed>=shaft_speed)
    if "output_speed_rating_rad_s" in part:
        checks["gearbox_output_speed"] = _number(part["output_speed_rating_rad_s"],"output_speed_rating_rad_s")>=speed
    running = _screen_running(part,points,ratio,gearbox_rating,motor_speed)
    if running:
        checks["running_points"] = all(v["passes"] for v in running.values())
    duty_result = minimum_period = integral = None
    if duty is not None:
        duty_result,minimum_period,integral = _screen_duty(part,duty,points,ratio,transfer,gearbox_rating,motor_rating)
        checks["duty_cycle"] = duty_result["passes"]
    elif "motor_continuous_torque_nm" in part:
        _number(part["motor_continuous_torque_nm"],"motor_continuous_torque_nm")
    if timing is not None:
        reasons = [key for key,value in checks.items() if not value and key not in ("running_points","duty_cycle")]
        for point in running.values():
            reasons.extend(point["failures"])
        if duty_result is None:
            reasons.append("missing_duty_cycle")
        else:
            reasons.extend(f for f in duty_result["failures"] if f!="continuous_motor_torque")
            if not reasons and minimum_period is None:
                reasons.append("positive_load_zero_continuous_rating")
        timing[name] = dict(minimum_period=None if reasons else minimum_period,reasons=sorted(set(reasons)),
                            integral=integral,rating=part.get("motor_continuous_torque_nm"))
    result = dict(name=name,ratio=float(ratio),passes=all(checks.values()),checks=checks,
                required_motor_torque_nm=minimum_holding_rating(shaft_torque,0.),
                motor_torque_headroom_nm=float(motor_rating-shaft_torque),
                required_motor_speed_rad_s=minimum_holding_rating(shaft_speed,0.),
                motor_speed_headroom_rad_s=float(motor_speed-shaft_speed),gearbox_output_headroom_nm=float(gearbox_rating-target),
                input_inertial_torque_bound_nm=float(rotor) if acceleration is not None else None)
    if duty_result is not None:
        result["duty_cycle"] = duty_result
    if running:
        result["running_points"] = running
    return result


def _synchronized_timing(periods,candidates,cap):
    """Intersect the six unions of upward-closed period constraints."""
    result = dict(scope="assessed catalog combinations",maximum_period_s=float(cap) if cap is not None else None,
                  current_period_s=None,proposed_period_s=None,minimum_extra_unloaded_dwell_s=None,
                  bottleneck_axes=[],passing_drives_by_axis={},deadline_headroom_s=None,
                  excluded_drives_by_axis={axis:{name:c["reasons"] for name,c in options.items() if c["reasons"]}
                                           for axis,options in candidates.items()})
    missing = [axis for axis,period in periods.items() if period is None]
    if missing or len(set(periods.values()))!=1:
        return dict(result,status="unassessed",reason="missing_duty_cycle" if missing else "unequal_current_periods",
                    current_period_by_axis_s={a:float(p) if p is not None else None for a,p in periods.items()})
    base = next(iter(periods.values()))
    result["current_period_s"] = _report_time(base)
    viable = {axis:{name:c["minimum_period"] for name,c in options.items() if c["minimum_period"] is not None} for axis,options in candidates.items()}
    blocked = [axis for axis,options in viable.items() if not options]
    if blocked:
        unknown = {"missing_curve","outside_curve","missing_running_efficiency","missing_running_torque",
                   "missing_continuous_torque_rating"}
        all_unresolved = all(any(c["reasons"] and set(c["reasons"])<=unknown for c in candidates[axis].values()) for axis in blocked)
        return dict(result,status="unassessed" if all_unresolved else "no_eligible_drive",blocked_axes=blocked)
    per_axis = {axis:min(options.values()) for axis,options in viable.items()}
    required = max(per_axis.values())
    extra = _report_time(required-base)
    proposed = base+Fraction(str(extra))
    result.update(minimum_extra_unloaded_dwell_s=extra,proposed_period_s=_report_time(proposed),
                  bottleneck_axes=[axis for axis,period in per_axis.items() if required>base and period==required],
                  minimum_period_by_axis_s={axis:_report_time(t) for axis,t in per_axis.items()},
                  passing_drives_by_axis={axis:[name for name,t in options.items() if t<=proposed] for axis,options in viable.items()},
                  deadline_headroom_s=float(cap-proposed) if cap is not None else None,
                  status="deadline_exceeded" if cap is not None and proposed>cap else "feasible")
    return result


def _deadline_ratings(periods,candidates,cap):
    from .startup_torque import _speed_bound
    result = dict(status="unassessed",available_unloaded_extension_s=None,axes={})
    if None in periods.values() or len(set(periods.values()))!=1:
        result["reason"] = "missing_or_unequal_duty_periods"
        return result
    base = next(iter(periods.values()))
    if base>cap:
        return dict(result,status="fixed_cycle_exceeds_deadline",fixed_cycle_shortfall_s=_report_time(base-cap))
    result["available_unloaded_extension_s"] = float(cap-base)
    unknown = {"missing_curve","outside_curve","missing_running_efficiency","missing_running_torque",
               "missing_continuous_torque_rating"}
    for axis,options in candidates.items():
        drives,eligible = {},{}
        for name,case in options.items():
            rating = case["rating"]
            integral = case["integral"]
            required = _speed_bound(integral/cap,lower=True) if integral is not None else None
            blockers = [r for r in case["reasons"] if r!="positive_load_zero_continuous_rating"]
            upgrade = None
            if blockers:
                status = "unassessed" if set(blockers)<=unknown else "blocked"
            else:
                exact = max(Fraction(0),Fraction(required)-Fraction(rating))
                upgrade = minimum_holding_rating(exact,0.)
                eligible[name] = exact
                status = "upgrade_required" if exact else "meets_deadline"
            drives[name] = dict(status=status,required_motor_continuous_torque_nm=required,
                                installed_motor_continuous_torque_nm=rating,upgrade_nm=upgrade,blocking_reasons=blockers)
        minimum = min(eligible.values(),default=None)
        status = ("upgrade_required" if minimum else "meets_deadline") if minimum is not None else (
            "unassessed" if any(d["status"]=="unassessed" for d in drives.values()) else "no_eligible_drive")
        result["axes"][axis] = dict(status=status,minimum_upgrade_nm=minimum_holding_rating(minimum,0.) if minimum is not None else None,
                                    minimum_upgrade_drives=[n for n,u in eligible.items() if u==minimum],drives=drives)
    statuses = {a["status"] for a in result["axes"].values()}
    result["status"] = next(s for s in ("no_eligible_drive","unassessed","upgrade_required","meets_deadline") if s in statuses)
    return result


def _least_cost_set(catalog,sizing,currency):
    result = dict(currency=currency,status=sizing["status"],total_cost=None,combination_count=0,axes={})
    if not sizing["axes"]:
        return dict(result,reason=sizing.get("reason",sizing["status"]))
    total = Fraction(0)
    count = 1
    for axis,assessment in sizing["axes"].items():
        prices = {}
        missing_prices,unassessed,excluded = [],[],{}
        for part in catalog["axes"][axis]["drives"]:
            name = part["name"]
            record = assessment["drives"][name]
            if not part.get("available",True):
                excluded[name] = "unavailable"
            elif record["status"]=="unassessed":
                unassessed.append(name)
            elif record["status"]!="meets_deadline":
                excluded[name] = record["status"]
            elif part.get("unit_cost") is None:
                missing_prices.append(name)
            else:
                prices[name] = Fraction(str(part["unit_cost"]))
        least = min(prices.values(),default=None)
        ties = [name for name,price in prices.items() if price==least]
        if least is not None:
            total += least
        count *= len(ties)
        if ties:
            status = "priced_assessed_only" if missing_prices or unassessed else "minimum_cost"
        elif missing_prices:
            status = "no_priced_feasible_drive"
        else:
            status = "unassessed" if unassessed else "no_feasible_drive"
        result["axes"][axis] = dict(status=status,minimum_unit_cost=float(least) if least is not None else None,
                                    minimum_cost_drives=ties,feasible_drives_missing_cost=missing_prices,
                                    unassessed_drives=unassessed,excluded_drives=excluded)
    statuses = {axis["status"] for axis in result["axes"].values()}
    status = next(s for s in ("no_feasible_drive","unassessed","no_priced_feasible_drive","priced_assessed_only","minimum_cost") if s in statuses)
    result.update(status=status,total_cost=float(total) if count else None,combination_count=count)
    return result


def _timed_stock_choices(catalog,timing):
    choices,coverage = {},{}
    unknown = {"missing_curve","outside_curve","missing_running_efficiency","missing_running_torque","missing_continuous_torque_rating"}
    for axis,options in timing.items():
        choices[axis] = {}
        missing_prices,unassessed = [],[]
        for part in catalog["axes"][axis]["drives"]:
            name = part["name"]
            if not part.get("available",True):
                continue
            record = options[name]
            if record["minimum_period"] is None:
                if record["reasons"] and set(record["reasons"])<=unknown:
                    unassessed.append(name)
            elif part.get("unit_cost") is None:
                missing_prices.append(name)
            else:
                choices[axis][name] = (record["minimum_period"],Fraction(str(part["unit_cost"])))
        if missing_prices or unassessed:
            coverage[axis] = dict(feasible_drives_missing_cost=missing_prices,unassessed_drives=unassessed)
    return choices,coverage


def _cost_cycle_frontier(catalog,periods,timing,currency,budget,cap):
    result = dict(currency=currency,points=[])
    if None in periods.values() or len(set(periods.values()))!=1:
        return dict(result,status="unassessed",reason="missing_or_unequal_duty_periods")
    base = next(iter(periods.values()))
    choices,coverage = _timed_stock_choices(catalog,timing)
    result["coverage_gaps"] = coverage
    blocked = [axis for axis,parts in choices.items() if not parts]
    if blocked:
        return dict(result,status="unassessed" if all(a in coverage for a in blocked) else "no_feasible_set",blocked_axes=blocked)
    # Sweep part arrivals. Only each axis's current minimum and its ties
    # can appear in the minimum-cost set at a given replayable period.
    arrivals = {}
    for axis,parts in choices.items():
        for name,(period,price) in parts.items():
            extra = _report_time(period-base)
            arrivals.setdefault(extra,[]).append((axis,name,price))
    prices,ties = {},{}
    previous_cost = None
    for extra,entries in sorted(arrivals.items()):
        for axis,name,price in entries:
            if axis not in prices or price<prices[axis]:
                prices[axis],ties[axis] = price,{}
            if price==prices[axis]:
                ties[axis][name] = extra
        if len(prices)!=len(choices):
            continue
        cost = sum(prices.values())
        if previous_cost is not None and cost>=previous_cost:
            continue
        previous_cost = cost
        proposed = base+Fraction(str(extra))
        possibly = [axis for axis,options in ties.items() if extra>0 and extra in options.values()]
        always = [axis for axis in possibly if all(start==extra for start in ties[axis].values())]
        result["points"].append(dict(period_s=_report_time(proposed),extra_unloaded_dwell_s=extra,total_cost=float(cost),
                    least_cost_drives_by_axis={axis:list(ties[axis]) for axis in choices},
                    least_cost_combination_count=math.prod(len(options) for options in ties.values()),
                    limiting_axes=possibly,always_limiting_axes=always,
                    deadline_met=proposed<=cap if cap is not None else None,within_budget=cost<=budget if budget is not None else None))
    return dict(result,status="priced_assessed_only" if coverage else "complete")


def _budget_cycle(catalog,periods,timing,budget,currency,cap):
    result = dict(currency=currency,budget=float(budget),fastest_period_s=None,extra_unloaded_dwell_s=None,
                  minimum_cost_at_fastest_period=None,minimum_catalog_cost=None,minimum_budget_shortfall=None,
                  least_cost_drives_by_axis={},least_cost_combination_count=0,deadline_met=None)
    if None in periods.values() or len(set(periods.values()))!=1:
        return dict(result,status="unassessed",reason="missing_or_unequal_duty_periods")
    base = next(iter(periods.values()))
    choices,coverage = _timed_stock_choices(catalog,timing)
    result["coverage_gaps"] = coverage
    blocked = [axis for axis,parts in choices.items() if not parts]
    if blocked:
        return dict(result,status="unassessed" if all(axis in coverage for axis in blocked) else "no_feasible_set",blocked_axes=blocked)
    def minimum_cost(period):
        total = Fraction(0)
        for parts in choices.values():
            cost = min((price for start,price in parts.values() if start<=period),default=None)
            if cost is None:
                return None
            total += cost
        return total
    breaks = sorted({start for parts in choices.values() for start,_ in parts.values()})
    floor_cost = minimum_cost(breaks[-1])
    result.update(minimum_catalog_cost=float(floor_cost),minimum_budget_shortfall=float(max(0,floor_cost-budget)))
    if floor_cost>budget:
        return dict(result,status="no_priced_set_within_budget" if coverage else "budget_insufficient")
    # At each breakpoint a part becomes available and the minimum price cannot increase.
    low,high = 0,len(breaks)-1
    while low<high:
        mid = (low+high)//2
        cost = minimum_cost(breaks[mid])
        if cost is None or cost>budget:
            low = mid+1
        else:
            high = mid
    extra = _report_time(breaks[low]-base)
    proposed = base+Fraction(str(extra))
    total = minimum_cost(proposed)
    remaining = budget-total
    count = 1
    alternatives = {}
    for axis,parts in choices.items():
        ready = {name:price for name,(start,price) in parts.items() if start<=proposed}
        minimum = min(ready.values())
        ties = [name for name,price in ready.items() if price==minimum]
        result["least_cost_drives_by_axis"][axis] = ties
        count *= len(ties)
        alternatives[axis] = {name:float(price-minimum) for name,price in ready.items() if price-minimum<=remaining}
    return dict(result,status="fastest_priced_assessed" if coverage else "fastest",
                fastest_period_s=_report_time(proposed),extra_unloaded_dwell_s=extra,
                minimum_cost_at_fastest_period=float(total),least_cost_combination_count=count,
                remaining_budget=float(remaining),alternative_premiums_by_axis=alternatives,
                deadline_met=proposed<=cap if cap is not None else None)


def screen_catalog(sizing, catalog):
    """Return every candidate's separate torque, speed and ratio verdicts, without ranking tied parts."""
    names = [joint.name for joint in ManipulatorSpec().joints()]
    if not isinstance(sizing,dict) or sizing.get("status") != "assessed" or set(sizing.get("joints",{})) != set(names):
        raise ValueError("A complete, assessed six-axis startup rating record is required")
    _fields(catalog,("axes",),("cycle_timing",))
    timed = "cycle_timing" in catalog
    frontier = False
    cap = currency = budget = None
    periods, timing = {},{}
    if timed:
        config = catalog["cycle_timing"]
        _fields(config,(),("maximum_period_s","cost_selection"))
        if "cost_selection" in config:
            selection = config["cost_selection"]
            _fields(selection,("currency",),("budget","pareto_frontier"))
            frontier = selection.get("pareto_frontier",False)
            if type(frontier) is not bool:
                raise ValueError("pareto_frontier must be true or false")
            if "budget" in selection:
                _number(selection["budget"],"budget")
                budget = Fraction(str(selection["budget"]))
            currency = selection["currency"]
            if not isinstance(currency,str) or not currency.strip() or ("maximum_period_s" not in config and budget is None and not frontier):
                raise ValueError("Cost selection requires a currency and maximum_period_s, a budget or a frontier request")
        if "maximum_period_s" in config:
            cap = _duration(config["maximum_period_s"],"maximum_period_s",positive=True)
    if not isinstance(catalog["axes"],dict) or set(catalog["axes"]) != set(names):
        raise ValueError("Drive catalog must specify all six axes of the sizing record")
    results = {}
    for axis in names:
        settings = catalog["axes"][axis]
        _fields(settings,("required_output_speed_rad_s","drives"),("allowed_ratios","maximum_abs_startup_acceleration_rad_s2","running_points","duty_cycle"))
        speed = _number(settings["required_output_speed_rad_s"],"required_output_speed_rad_s")
        acceleration = None
        if "maximum_abs_startup_acceleration_rad_s2" in settings:
            acceleration = _number(settings["maximum_abs_startup_acceleration_rad_s2"],"maximum_abs_startup_acceleration_rad_s2")
        allowed = None
        if "allowed_ratios" in settings:
            ratios = settings["allowed_ratios"]
            if not isinstance(ratios,list) or not ratios:
                raise ValueError("allowed_ratios requires a nonempty list")
            allowed = {_number(r,"allowed ratio",positive=True) for r in ratios}
        if not isinstance(settings["drives"],list):
            raise ValueError("drives must be a list of named combinations")
        record = sizing["joints"][axis]
        target = _number(record["required_installed_rating_nm"],"required_installed_rating_nm")
        # A governing output on another axis can still witness this axis accelerating.
        if acceleration is not None:
            known = [abs(combo["accelerations_rad_s2"][axis]) for other in sizing["joints"].values()
                     for combo in (other.get("witness") or {}).get("governing_combinations",())
                     if axis in combo["accelerations_rad_s2"]]
            if any(_number(v,"witness acceleration")>acceleration for v in known):
                raise ValueError(f"Acceleration bound on {axis} is below a recorded startup witness")
        points = _running_points(settings)
        duty = _read_duty(settings,points)
        if timed:
            periods[axis] = duty[-1] if duty is not None else None
            timing[axis] = {}
        parts = [_screen_part(p,target,speed,allowed,acceleration,points,duty,timing.get(axis)) for p in settings["drives"]]
        if len({p["name"] for p in parts}) != len(parts):
            raise ValueError(f"Repeated drive name on {axis}")
        viable = [p["name"] for p in parts if p["passes"]]
        results[axis] = dict(required_installed_rating_nm=float(target),required_output_speed_rad_s=float(speed),
                             startup_witness=record.get("witness"),passing_drives=viable,drives=parts)
    result = dict(all_axes_have_passing_drive=all(r["passing_drives"] for r in results.values()),axes=results)
    if timed:
        result["cycle_timing"] = _synchronized_timing(periods,timing,cap)
        if cap is not None:
            sizing_at_cap = _deadline_ratings(periods,timing,cap)
            result["cycle_timing"]["deadline_rating_sizing"] = sizing_at_cap
            if currency is not None:
                result["cycle_timing"]["cost_selection"] = _least_cost_set(catalog,sizing_at_cap,currency)
        if frontier:
            result["cycle_timing"]["cost_cycle_frontier"] = _cost_cycle_frontier(catalog,periods,timing,currency,budget,cap)
        if budget is not None:
            result["cycle_timing"]["budget_timing"] = _budget_cycle(catalog,periods,timing,budget,currency,cap)
    return result


def write_drive_bom(path,report,catalog,point_index,choices):
    """Publish six selected units for one feasible frontier point at a new path."""
    from .selection_csv import _write_csv
    from .startup_torque import _speed_bound
    if type(point_index) is not int or point_index<1:
        raise ValueError("Specify a one-based frontier point")
    frontier = report.get("cycle_timing",{}).get("cost_cycle_frontier",{})
    points = frontier.get("points",[])
    if point_index>len(points):
        raise ValueError("Requested frontier point is missing")
    point = points[point_index-1]
    if point.get("deadline_met") is False or point.get("within_budget") is False:
        raise ValueError("The chosen point exceeds the deadline or budget")
    # Recheck the procurement decision using the given catalog, including
    # availability, original startup demands and the governing accelerations.
    sizing = dict(status="assessed",joints={a:dict(required_installed_rating_nm=r["required_installed_rating_nm"],
                         witness=r["startup_witness"]) for a,r in report["axes"].items()})
    live = screen_catalog(sizing,catalog)
    if live["cycle_timing"].get("cost_cycle_frontier")!=frontier or live["axes"]!=report["axes"]:
        raise ValueError("The catalog no longer matches the reported frontier")
    if not isinstance(choices,dict) or choices.keys()-point["least_cost_drives_by_axis"].keys():
        raise ValueError("BOM drive choices must name known axes")
    identity = report.get("source_candidate",{})
    currency = catalog["cycle_timing"]["cost_selection"]["currency"]
    rows = []
    for axis,tied in point["least_cost_drives_by_axis"].items():
        name = choices.get(axis,tied[0] if len(tied)==1 else None)
        if name not in tied:
            raise ValueError(f"Choose one tied drive on {axis} from {tied}")
        settings = catalog["axes"][axis]
        part = next(p for p in settings["drives"] if p["name"]==name)
        assessed = live["axes"][axis]
        drive = next(d for d in assessed["drives"] if d["name"]==name)
        running = _running_points(settings)
        duty = _read_duty(settings,running)
        _,_,integral = _screen_duty(part,duty,running,Fraction(part["ratio"]),Fraction(part["blocked_output_transfer_factor"]),
                                    Fraction(part["output_torque_rating_nm"]),Fraction(part["motor_torque_rating_nm"]))
        period = duty[-1]+Fraction(str(point["extra_unloaded_dwell_s"]))
        rms = _speed_bound(integral/period,lower=True)
        rows.append(dict(axis=axis,drive=name,quantity=1,currency=currency,unit_cost=part["unit_cost"],
            set_total_cost=point["total_cost"],frontier_point=point_index,period_s=point["period_s"],
            extra_unloaded_dwell_s=point["extra_unloaded_dwell_s"],catalog_coverage=frontier["status"],
            budget=catalog["cycle_timing"]["cost_selection"].get("budget"),maximum_period_s=catalog["cycle_timing"].get("maximum_period_s"),
            layout=identity.get("layout"),length_change_m=identity.get("length_change_m"),
            **{key:identity.get(key) for key in _DIMENSIONS},ratio=part["ratio"],
            required_output_torque_nm=assessed["required_installed_rating_nm"],output_torque_rating_nm=part["output_torque_rating_nm"],
            required_output_speed_rad_s=assessed["required_output_speed_rad_s"],output_speed_rating_rad_s=part.get("output_speed_rating_rad_s"),
            required_startup_motor_torque_nm=drive["required_motor_torque_nm"],motor_torque_rating_nm=part["motor_torque_rating_nm"],
            required_motor_speed_rad_s=drive["required_motor_speed_rad_s"],motor_max_speed_rad_s=part["motor_max_speed_rad_s"],
            cycle_rms_motor_torque_nm=rms,motor_continuous_torque_nm=part["motor_continuous_torque_nm"],
            blocked_output_transfer_factor=part["blocked_output_transfer_factor"],
            running_transfer_efficiency=part.get("running_transfer_efficiency"),
            source_report=report.get("source_report"),source_catalog=report.get("source_catalog")))
    _write_csv({"comparisons":[rows]},path,tuple(rows[0]),iter)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("catalog",type=Path)
    parser.add_argument("--cost-cycle-frontier",action="store_true",help="Report nondominated six-axis stock cost and cycle periods")
    parser.add_argument("--export-drive-bom",type=Path,metavar="NEW_CSV",help="Export a feasible selected frontier set to a new CSV")
    parser.add_argument("--frontier-point",type=int,help="One-based cost-cycle frontier point for the BOM")
    parser.add_argument("--choose-drive",nargs=2,action="append",metavar=("AXIS","DRIVE"),help="Select a minimum-cost tie on the chosen point")
    parser.add_argument("--budget",type=float,help="Override the budget in the catalog cost-selection currency")
    parser.add_argument("--layout",required=True)
    parser.add_argument("--length-change-m",type=float,required=True)
    parser.add_argument("--profile-m",type=float,nargs=3,required=True,metavar=("HEIGHT","WIDTH","WALL"))
    args = parser.parse_args(argv)
    try:
        sizing = read_candidate(args.report,args.layout,args.length_change_m,args.profile_m)
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        if (args.export_drive_bom is None)!=(args.frontier_point is None) or (args.choose_drive and args.export_drive_bom is None):
            raise ValueError("BOM export requires both --export-drive-bom and --frontier-point")
        if args.budget is not None or args.cost_cycle_frontier or args.export_drive_bom:
            selection = catalog.get("cycle_timing",{}).get("cost_selection")
            if not isinstance(selection,dict):
                raise ValueError("Budget or frontier requires cycle_timing.cost_selection with a currency")
            if args.budget is not None:
                selection["budget"] = args.budget
            if args.cost_cycle_frontier or args.export_drive_bom:
                selection["pareto_frontier"] = True
        result = screen_catalog(sizing,catalog)
        result["source_candidate"] = dict(layout=args.layout,length_change_m=args.length_change_m,**dict(zip(_DIMENSIONS,args.profile_m)))
        if args.export_drive_bom:
            choices = dict(args.choose_drive or [])
            if len(choices)!=len(args.choose_drive or []):
                raise ValueError("Each axis may have only one BOM choice")
            result.update(source_report=str(args.report),source_catalog=str(args.catalog))
            write_drive_bom(args.export_drive_bom,result,catalog,args.frontier_point,choices)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,KeyError,ValueError,TypeError,OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
