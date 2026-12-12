"""Select upper-arm and forearm tube gauges from a finite candidate set."""
import argparse
from dataclasses import replace
from fractions import Fraction
from itertools import groupby, pairwise, product
import json
import math

import numpy as np

from core.materials import get_material
from physics.buckling import analyze_column
from .arm import joint_segment_samples, starting_sections
from .payload import _elastic_play_budget, _pose_play, default_waypoints, load_waypoints, screen
from .spec import SPEC


def _gauges(values, section):
    if not 1 <= len(values) <= 8:
        raise ValueError("Supply 1 to 8 candidate gauges per tube")
    if any(not math.isfinite(w) or not 0 < 2*w < min(section.outer_width_m, section.outer_height_m)
           for w in values):
        raise ValueError("Each gauge must be positive and leave a hollow section")
    return sorted(set(values))


def _column_check(section, material, length, k, compression, required_factor, model="euler", compressive_yield_pa=None):
    props = section.genome(material.id).section_properties()
    sy = material.yield_strength_pa if compressive_yield_pa is None else compressive_yield_pa
    result = analyze_column(material.axial_modulus_pa(), sy, props.area_m2,
                            min(props.i_x_m4, props.i_y_m4), length, compression, k_factor=k)
    capacity = None
    branch = None
    if result.euler_valid:
        branch, capacity = "euler", result.critical_load_n
    elif model == "johnson-euler":
        # Johnson's parabola meets the Euler curve tangentially at Cc.
        ratio = result.slenderness / result.critical_slenderness
        stress = sy * (1 - .5 * ratio**2)
        branch, capacity = "johnson", props.area_m2 * stress
    factor = None
    if compression == 0:
        status = "no_compression"
    elif capacity is None:
        status = "outside_elastic_range"
    else:
        factor = capacity / compression
        status = "passes" if factor >= required_factor else "below_required_factor"
    return dict(status=status, compression_n=compression, k_factor=k, slenderness=result.slenderness,
                transition_slenderness=result.critical_slenderness, ideal_euler_load_n=result.critical_load_n,
                elastic_load_factor=factor if branch == "euler" else None, model_branch=branch,
                model_capacity_n=capacity, model_load_factor=factor, qualifies=status in ("no_compression", "passes"))


def _clip_compression(span, bias, slope, limit, pose, details, field, constraint, unit):
    """Intersect one signed affine compression with its admissible ceiling."""
    if slope == 0:
        if bias <= limit:
            return
        reason = f"Constant {field} compression exceeds the qualified range"
        witness = dict(**details, constraint=constraint, **{"compression_"+unit:bias})
    else:
        edge = (limit-bias)/slope
        side = "max" if slope > 0 else "min"
        previous = span[side+"_payload_kg"]
        if (side == "max" and (previous is None or edge < previous)) or (side == "min" and edge > previous):
            for old in ("_corner","_shear","_von_mises","_column","_plate","_joint"):
                span.pop(side+old,None)
            span.update({side+"_payload_kg":edge,side+"_constraint":constraint,side+"_pose":pose,
                         side+"_"+field:dict(**details,**{"compression_"+unit:limit})})
        low,high = span["min_payload_kg"],span["max_payload_kg"]
        if high is None or low <= high:
            return
        reason = f"{field.capitalize()} and other payload intervals do not overlap"
        witness = dict(**details,constraint=constraint,conflicting_min_kg=low,conflicting_max_kg=high)
    span.update(feasible=False,min_payload_kg=None,max_payload_kg=None,pose=pose,reason=reason,
                target_within_interval=False,**{field+"_witness":witness})


def _column_payload_interval(base, columns, forces, factor, target):
    """Intersect signed axial compression with each tube's admissible column force."""
    span = dict(base)
    if not span["feasible"]:
        return span
    for pose, members in forces.items():
        for link,(bias,slope) in members.items():
            col = columns[link]
            critical = col["model_capacity_n"]
            # If Euler is inapplicable, only noncompressive states are qualified.
            limit = critical/factor if critical is not None else 0.
            check = "column_buckling" if critical is not None else "column_model_applicability"
            details = dict(link=link, model_branch=col["model_branch"], k_factor=col["k_factor"],
                           model_capacity_n=critical, required_factor=factor, allowable_compression_n=limit,
                           compression_bias_n=bias, compression_slope_n_per_kg=slope)
            _clip_compression(span,bias,slope,limit,pose,details,"column",check,"n")
            if not span["feasible"]:
                return span
    span["target_within_interval"] = target >= span["min_payload_kg"] and (
            span["max_payload_kg"] is None or target <= span["max_payload_kg"])
    return span


def _plate_fibers(section, stresses):
    t = section.wall_thickness_m
    h, w = section.outer_height_m-t, section.outer_width_m-t
    sy = stresses["normal_gradient_y_pa_m"]*h/2
    sz = stresses["normal_gradient_z_pa_m"]*w/2
    axial = stresses["axial_stress_pa"]
    corners = {(y,z):axial+y*sy+z*sz for y in (-1,1) for z in (-1,1)}
    for face, width, pair in (("+y",w,((1,-1),(1,1))), ("-y",w,((-1,-1),(-1,1))),
                              ("+z",h,((-1,1),(1,1))), ("-z",h,((-1,-1),(1,-1)))):
        yield face,width,{f"{'+' if y>0 else '-'}y,{'+' if z>0 else '-'}z":corners[y,z] for y,z in pair}


def _plate_checks(section, stresses, material, k, proportional_limit, design_factor=1.):
    """Screen each ideal flat wall against a uniform envelope of its root stress."""
    t = section.wall_thickness_m
    checks = {}
    for face,width,fibers in _plate_fibers(section,stresses):
        normal = min(fibers.values())
        critical = k * math.pi**2 * material.axial_modulus_pa() / (12 * (1 - material.poisson_ratio**2)) * (t/width)**2
        allowable = critical/design_factor if critical <= proportional_limit else 0.
        compression = max(0., -normal)
        if not compression:
            status = "no_compression"
        elif critical > proportional_limit:
            status = "outside_elastic_range"
        else:
            if compression <= allowable:
                status = "passes"
            else:
                status = "over_critical_stress" if compression > critical else "over_design_allowable"
        checks[face] = dict(width_m=width, compression_pa=compression, ideal_critical_pa=critical,
                            design_factor=design_factor, allowable_compression_pa=allowable, status=status, qualifies=status in ("passes", "no_compression"))
    return checks


def _plate_interval(base, sections, faces, cases, proportional_limit, target):
    span = dict(base)
    if not span["feasible"]:
        return span
    unloaded,unit = cases
    for pose, point in unloaded.items():
        for link,tube in point["tubes"].items():
            biases = _plate_fibers(sections[link],tube)
            slopes = _plate_fibers(sections[link],unit[pose]["tubes"][link])
            for (face,width,biases_at_face),(_,_,slopes_at_face) in zip(biases,slopes,strict=True):
                plate = faces[f"{link}:{face}"]
                critical = plate["ideal_critical_pa"]
                elastic = critical <= proportional_limit
                limit = plate["allowable_compression_pa"]
                for corner,normal in biases_at_face.items():
                    bias,slope = -normal,-slopes_at_face[corner]
                    details = dict(link=link,face=face,midline_corner=corner,plate_width_m=width,
                                   ideal_critical_pa=critical,proportional_limit_pa=proportional_limit,
                                   design_factor=plate["design_factor"],allowable_compression_pa=limit,
                                   compression_bias_pa=bias,compression_slope_pa_per_kg=slope)
                    check = "local_plate_buckling" if elastic else "plate_model_applicability"
                    _clip_compression(span,bias,slope,limit,pose,details,"plate",check,"pa")
                    if not span["feasible"]:
                        return span
    span["target_within_interval"] = target >= span["min_payload_kg"] and (
            span["max_payload_kg"] is None or target <= span["max_payload_kg"])
    return span


POINT_ALLOWABLES = (
    ("stress", "peak_root_stress_pa", "allowable_root_stress_pa", "Pa"),
    ("displacement", "peak_tool_displacement_m", "allowable_tool_displacement_m", "m"),
    ("beam_axial", "peak_beam_axial_displacement_m", "allowable_beam_axial_displacement_m", "m"),
    ("rotation", "peak_tool_rotation_rad", "allowable_tool_rotation_rad", "rad"),
    ("pointing", "peak_pointing_error_rad", "allowable_pointing_error_rad", "rad"),
    ("target", "peak_target_offset_m", "allowable_target_offset_m", "m"),
    ("shear", "peak_torsional_shear_pa", "allowable_torsional_shear_pa", "Pa"),
    ("von_mises", "peak_root_von_mises_pa", "allowable_root_von_mises_pa", "Pa"))


def _tradeoff(row, report):
    """Group failed checks across discrete endpoints, preserving one measured witness."""
    findings = {}
    for endpoint, point in row.get("endpoints", {"nominal": row}).items():
        if point["passes"]:
            continue

        def record(check, location, pose, demand, limit, unit, kind="over_limit"):
            key = (check, location, kind)
            finding = findings.setdefault(key, dict(check=check, location=location, kind=kind, endpoints=[]))
            finding["endpoints"].append(endpoint)
            # Within one check and location, retain the largest excess in native units.
            if "witness" not in finding or demand-limit > finding["witness"]["excess"]:
                finding["witness"] = dict(endpoint=endpoint, pose=pose, demand=demand, limit=limit,
                                          excess=demand-limit, unit=unit)

        for check, field, allowable, unit in POINT_ALLOWABLES:
            if not point.get(check + "_passes", True):
                record(check, point.get(check + "_link", "tool"), point[check + "_pose"],
                       point[field], report[allowable], unit)
        if "paired_increase_checks" in point:
            stress = point["paired_increase_checks"]["root_stress"]
            bending = point["paired_increase_checks"]["tool_bending"]
            if not stress["passes"]:
                record("paired_root_stress", stress["link"], stress["pose"], stress["delta_magnitude_pa"], stress["limit_pa"], "Pa")
            if not bending["passes"]:
                record("paired_tool_bending", "tool", bending["pose"], bending["delta_m"], bending["limit_m"], "m")
        budget = point.get("elastic_backlash_budget")
        if budget and budget["verdict"] != "bounded_within_limit":
            observed = budget["verdict"] == "observed_exceedance"
            pose = budget["witness_pose"] if observed else budget["governing_pose"]
            demand = budget["poses"][pose]["sampled_combined_m"] if observed else budget["peak_bound_m"]
            record("elastic_backlash", "tool", pose, demand, budget["allowable_m"], "m", budget["verdict"])
        if "stress_displacement_headroom" in point:
            gate = point["stress_displacement_headroom"]
            for check, fraction in gate["fractions"].items():
                if fraction < gate["required"]:
                    record(check + "_headroom", point.get(check + "_link", "tool"), point[check + "_pose"],
                           gate["required"], fraction, "fraction", "insufficient_headroom")
        for joint in point.get("overloaded_joints", []):
            record("torque", joint["joint"], joint["limiting_pose"], joint["required_nm"],
                   report["torque_limits_nm"][joint["joint"]], "N m")
        for mode, allowable in report.get("principal_allowables_pa", {}).items():
            check = "principal_" + mode
            principal = point[check]
            if not principal["passes"]:
                record(check, principal["link"], principal["pose"], abs(principal["signed_pa"]), allowable, "Pa")
        for mode, allowable in report.get("root_normal_allowables_pa", {}).items():
            check = "root_normal_" + mode
            item = point[check]
            if not item["passes"]:
                record(check, item["link"], item["pose"], item["demand_pa"], allowable, "Pa")
        for link, col in point.get("columns", {}).items():
            if col["status"] == "outside_elastic_range":
                record("column_min_slenderness", link, col["pose"], col["transition_slenderness"],
                       col["slenderness"], "1", "unassessed")
            elif not col["qualifies"]:
                record("column_factored_compression", link, col["pose"],
                       report["buckling_min_factor"] * col["compression_n"], col["model_capacity_n"], "N")
        for face, plate in point.get("root_plates", {}).items():
            if plate["status"] == "outside_elastic_range":
                record("plate_elastic_range", face, plate["pose"], plate["ideal_critical_pa"],
                       report["plate_proportional_limit_pa"], "Pa", "unassessed")
            elif not plate["qualifies"]:
                record("plate_compression", face, plate["pose"], plate["compression_pa"],
                       plate["allowable_compression_pa"], "Pa")
    best = report["selected"]
    return dict(upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"],
                passes=row["passes"], selected=row is best, arm_link_mass_kg=row["arm_link_mass_kg"],
                mass_delta_vs_selected_kg=None if best is None else row["arm_link_mass_kg"]-best["arm_link_mass_kg"],
                findings=list(findings.values()))


def _load_endpoints(row, target_kg, reserve_kg, endpoints):
    cases = [("target", target_kg, row)]
    if reserve_kg:
        cases.append(("reserve", target_kg + reserve_kg, row["reserve_case"]))
    for case, mass, result in cases:
        for endpoint, point in result.get("endpoints", {"nominal": result}).items():
            if endpoints is None or endpoint in endpoints:
                yield case, mass, endpoint, point


def _root_stress_headroom(row, target_kg, reserve_kg, limit_pa, endpoints=None):
    case, mass, endpoint, point = max(_load_endpoints(row, target_kg, reserve_kg, endpoints),
                                      key=lambda item: item[3]["peak_root_stress_pa"])
    demand = point["peak_root_stress_pa"]
    return dict(limit_pa=limit_pa, demand_pa=demand, headroom_pa=limit_pa-demand,
                witness=dict(load_case=case, payload_kg=mass, endpoint=endpoint,
                             link=point["stress_link"], pose=point["stress_pose"]))


def displacement_point(row, target_kg, reserve_kg, *, endpoints=None):
    """Measure the worst tool translation across configured point loads and wall endpoints."""
    case, mass, endpoint, peak = max(_load_endpoints(row, target_kg, reserve_kg, endpoints),
                                     key=lambda item: item[3]["peak_tool_displacement_m"])
    spare = row.get("mass_budget_spare_kg")
    return dict(upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"],
                arm_link_mass_kg=row["arm_link_mass_kg"], worst_displacement_m=peak["peak_tool_displacement_m"],
                within_mass_budget=None if spare is None else spare >= 0, mass_budget_spare_kg=spare,
                witness=dict(load_case=case, payload_kg=mass, endpoint=endpoint, pose=peak["displacement_pose"]))


def _tool_headroom(row, target_kg, reserve_kg, limit_m, *, endpoints=None):
    point = displacement_point(row, target_kg, reserve_kg, endpoints=endpoints)
    demand = point["worst_displacement_m"]
    return dict(limit_m=limit_m, demand_m=demand, headroom_m=limit_m-demand, witness=point["witness"])


def _stress_displacement_comparison(stress, tool):
    utilization = dict(root_normal_stress=stress["demand_pa"]/stress["limit_pa"],
                       tool_displacement=tool["demand_m"]/tool["limit_m"])
    peak = max(utilization.values())
    return dict(utilization=utilization, governing_checks=[k for k, v in utilization.items() if v == peak],
                witnesses=dict(root_normal_stress=stress["witness"], tool_displacement=tool["witness"]))


def _fractional_headroom(utilization):
    # One is reserved for exactly zero utilization, even below one ulp at unity.
    return min(1.-utilization, math.nextafter(1., 0.)) if utilization > 0 else 1.


def _margin_stock(row, target, reserve, stress_limit, tool_limit):
    stress = _root_stress_headroom(row, target, reserve, stress_limit)
    tool = _tool_headroom(row, target, reserve, tool_limit)
    comparison = _stress_displacement_comparison(stress, tool)
    peak = max(comparison["utilization"].values())
    return dict(upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"],
                arm_link_mass_kg=row["arm_link_mass_kg"], peak_utilization=peak,
                minimum_fractional_headroom=_fractional_headroom(peak), **comparison)


def _margin_rank(stock):
    return stock["peak_utilization"], stock["arm_link_mass_kg"], stock["upper_wall_m"], stock["forearm_wall_m"]


def _rank_stress_displacement(rows, target, reserve, stress_limit, tool_limit):
    points = (_margin_stock(row, target, reserve, stress_limit, tool_limit) for row in rows
              if row["passes"] and row.get("payload_tolerance", True) is not None)
    return sorted(points, key=_margin_rank)


def _mass_displacement_frontier(rows, target_kg, reserve_kg):
    """Return load-qualified designs undominated in nominal mass and worst tool displacement."""
    points = []
    for row in rows:
        if not row.get("load_cases_pass", row["passes"]):
            continue
        points.append(displacement_point(row, target_kg, reserve_kg))
    return _mass_frontier(points, lambda p: p["worst_displacement_m"])


def _mass_frontier(points, cost):
    """Minimize nominal mass and the supplied cost, retaining exact objective ties."""
    ordered = sorted(points, key=lambda p: (p["arm_link_mass_kg"], cost(p), p["upper_wall_m"], p["forearm_wall_m"]))
    frontier = []
    for point in ordered:
        if not frontier:
            frontier.append(point)
            continue
        prior = frontier[-1]
        if cost(point) < cost(prior) or (cost(point) == cost(prior) and point["arm_link_mass_kg"] == prior["arm_link_mass_kg"]):
            frontier.append(point)
    return frontier


def minimum_holding_rating(demand, reserve):
    minimum = Fraction(demand) / (1 - Fraction(reserve))
    try:
        rating = float(minimum)
    except OverflowError as exc:
        raise ValueError("Required holding rating exceeds the finite numeric range") from exc
    if rating < minimum:
        rating = math.nextafter(rating, math.inf)
    if not math.isfinite(rating):
        raise ValueError("Required holding rating exceeds the finite numeric range")
    return rating


def _stock_holding_requirements(stock, target, reserve, ratings, holding_rating_reserve):
    peaks = {}
    for case, mass, endpoint, actual in _load_endpoints(stock, target, reserve, None):
        for req in actual["joint_requirements"]:
            joint = req["joint"]
            if joint not in peaks or req["required_nm"] > peaks[joint]["required_nm"]:
                peaks[joint] = dict(required_nm=req["required_nm"], spare_nm=req["spare_nm"],
                                    witness=dict(load_case=case, payload_kg=mass, endpoint=endpoint,
                                                 pose=req["limiting_pose"]))
    for joint, entry in peaks.items():
        entry["rating_nm"] = ratings[joint]
        entry["utilization"] = entry["required_nm"] / ratings[joint]
        if holding_rating_reserve is not None:
            rating = minimum_holding_rating(entry["required_nm"], holding_rating_reserve)
            entry["minimum_rating_for_reserve_nm"] = rating
            entry["additional_rating_nm"] = max(0., rating-ratings[joint])
    return peaks


def _screen_holding_catalog(candidates, common, joint_names):
    ratings = {}
    for joint, value in candidates:
        if joint not in joint_names:
            raise ValueError(f"Unknown output rating catalog joint: {joint}")
        if isinstance(value, bool):
            raise ValueError("Catalog output ratings must be positive finite torques")
        rating = float(value)
        if not math.isfinite(rating) or rating <= 0:
            raise ValueError("Catalog output ratings must be positive finite torques")
        ratings.setdefault(joint, set()).add(rating)
    result = {}
    for joint, values in ratings.items():
        ordered = sorted(values)
        requirement = common.get(joint)
        minimum = None if requirement is None else requirement["minimum_rating_for_reserve_nm"]
        selected = None if minimum is None else next((v for v in ordered if v >= minimum), None)
        result[joint] = dict(candidate_ratings_nm=ordered, required_rating_nm=minimum, selected_rating_nm=selected,
                             shortfall_nm=None if minimum is None else max(0., minimum-ordered[-1]))
    return result


def _shared_holding_rating(joints, catalog):
    if (len(joints) < 2 or len(set(joints)) != len(joints) or any(j not in catalog for j in joints)):
        raise ValueError("Shared holding rating requires at least two distinct joints with candidate ratings")
    shared = sorted(set.intersection(*(set(catalog[j]["candidate_ratings_nm"]) for j in joints)))
    requirements = [catalog[j]["required_rating_nm"] for j in joints]
    threshold = max(requirements) if all(v is not None for v in requirements) else None
    selected = None if threshold is None else next((v for v in shared if v >= threshold), None)
    return dict(joints=list(joints), common_candidate_ratings_nm=shared, required_rating_nm=threshold,
                selected_rating_nm=selected, shortfall_nm=None if threshold is None or not shared else max(0., threshold-shared[-1]),
                extra_vs_individual_nm=None if selected is None else {
                    j:selected-catalog[j]["selected_rating_nm"] for j in joints})


def _frontier_holding_torques(frontier, requirements):
    """Compare margin-adjusted peak holding requirements against the lightest frontier stock."""
    reference = None
    for point in frontier:
        peaks = {j: dict(v) for j, v in requirements[point["upper_wall_m"], point["forearm_wall_m"]].items()}
        if reference is None:
            reference = peaks
        for joint, entry in peaks.items():
            entry["delta_vs_lightest_nm"] = entry["required_nm"] - reference[joint]["required_nm"]
        peak = max(entry["utilization"] for entry in peaks.values())
        point["peak_holding_utilization"] = peak
        point["governing_holding_joints"] = [joint for joint, entry in peaks.items() if entry["utilization"] == peak]
        point["holding_torques_by_joint"] = peaks


def _frontier_upgrades(frontier):
    """Compare adjacent distinct mass/headroom levels after dominance filtering."""
    levels = []
    for (mass, margin), points in groupby(frontier, key=lambda p: (p["arm_link_mass_kg"], p["minimum_fractional_headroom"])):
        gauges = [{k:p[k] for k in ("upper_wall_m", "forearm_wall_m")} for p in points]
        levels.append(dict(mass_kg=mass, headroom_fraction=margin, gauges=gauges))
    upgrades = []
    for current, following in pairwise(levels):
        delta_mass = following["mass_kg"] - current["mass_kg"]
        gain = following["headroom_fraction"] - current["headroom_fraction"]
        upgrades.append(dict(current=current, following=following, additional_mass_kg=delta_mass,
                             gain_percentage_points=100*gain))
    return upgrades


def _payload_tolerance(interval, target):
    if not interval["feasible"] or not interval["target_within_interval"]:
        return None
    low = target-interval["min_payload_kg"]
    high = None if interval["max_payload_kg"] is None else interval["max_payload_kg"]-target
    lower_limits = high is None or low <= high
    width = low if lower_limits else high
    result = dict(target_kg=target, symmetric_tolerance_kg=width, min_operating_kg=target-width,
                max_operating_kg=target+width, limiting_side="lower" if lower_limits else "upper",
                witness=interval["lower_witness" if lower_limits else "upper_witness"])
    for field in ("root_normal_allowables_pa","torsional_shear_allowable_pa","von_mises_allowable_pa","column_model","plate_model"):
        if field in interval:
            result[field] = interval[field]
    return result


def payload_tolerance_rank(row):
    return (-row["payload_tolerance"]["symmetric_tolerance_kg"], row["arm_link_mass_kg"],
            row["upper_wall_m"],row["forearm_wall_m"])


def _select_candidate(rows, frontier, objective):
    if objective == "max-symmetric-payload":
        return min((r for r in rows if r["passes"] and r["payload_tolerance"] is not None), key=payload_tolerance_rank, default=None)
    if objective == "min-mass":
        return min((r for r in rows if r["passes"]),
                   key=lambda r: (r["arm_link_mass_kg"], r["upper_wall_m"], r["forearm_wall_m"]), default=None)
    point = min((p for p in frontier if p["within_mass_budget"] is not False),
                key=lambda p: (p["worst_displacement_m"], p["arm_link_mass_kg"], p["upper_wall_m"], p["forearm_wall_m"]),
                default=None)
    if point is None:
        return None
    return next(r for r in rows if (r["upper_wall_m"], r["forearm_wall_m"]) ==
                (point["upper_wall_m"], point["forearm_wall_m"]))


def _wall_axial_interval(endpoints, target_kg, reserve_kg, field="beam_axial_payload_interval"):
    lower = upper = None
    low_witness = high_witness = None
    for name, row in endpoints.items():
        span = row[field]
        wall = dict(endpoint=name, upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"])
        if not span["feasible"]:
            return dict(feasible=False, min_payload_kg=None, max_payload_kg=None, reason=span["reason"],
                        infeasible_witness=dict(**wall, pose=span.get("pose"), **span.get("stress_witness",{}), **span.get("column_witness",{}), **span.get("plate_witness",{})),
                        target_within_interval=False, reserve_within_interval=False)
        for side in ("min","max"):
            mass = span[side+"_payload_kg"]
            if mass is None:
                continue
            witness = dict(**wall, payload_kg=mass, constraint=span[side+"_constraint"],
                           pose=span[side+"_pose"], joint=span.get(side+"_joint"))
            for extra in ("_corner","_shear","_von_mises","_column","_plate","_elastic_play"):
                if side+extra in span:
                    witness.update(span[side+extra])
            if side == "min" and (lower is None or mass > lower):
                lower, low_witness = mass, witness
            if side == "max" and (upper is None or mass < upper):
                upper, high_witness = mass, witness
    feasible = upper is None or lower <= upper
    def accepts(mass):
        return feasible and mass >= lower and (upper is None or mass <= upper)
    result = dict(feasible=feasible, min_payload_kg=lower if feasible else None, max_payload_kg=upper if feasible else None,
                  lower_witness=low_witness, upper_witness=high_witness, target_within_interval=accepts(target_kg),
                  reserve_within_interval=accepts(target_kg+reserve_kg))
    if not feasible:
        result["reason"] = "Wall endpoint payload intervals do not overlap"
    return result


def _service_range_check(span, low, high):
    uncovered = []
    if not span["feasible"]:
        uncovered.append(dict(side="empty_interval", reason=span["reason"],
                              witness=span.get("infeasible_witness"),
                              lower_witness=span.get("lower_witness"), upper_witness=span.get("upper_witness")))
    else:
        for side, mass in (("lower",low), ("upper",high)):
            bound = span["min_payload_kg" if side == "lower" else "max_payload_kg"]
            if bound is not None and (mass < bound if side == "lower" else mass > bound):
                uncovered.append(dict(side=side, requested_kg=mass, certified_boundary_kg=bound,
                                      shortfall_kg=abs(mass-bound), witness=span[side+"_witness"]))
    return dict(passes=not uncovered, requested_kg=[low,high], uncovered=uncovered)


def _bending_interval(base, alt, masses, limit, depth):
    lo, hi = masses
    endpoint_values = [(math.hypot(*c)-math.hypot(*b), m) for b,c,m in zip(base, alt, masses)]
    observed, at = max(endpoint_values, key=lambda item:item[0])
    bound, bound_mass = max(((math.hypot(*(c-b)), m) for b,c,m in zip(base, alt, masses)),
                            key=lambda item:item[0])
    if lo == hi:
        return dict(increase_m=observed, payload_kg=at), dict(bound_m=observed, payload_kg=at), 0
    if not depth or observed > limit or bound <= limit:
        return dict(increase_m=observed, payload_kg=at), dict(bound_m=bound, payload_kg=bound_mass), 0

    leaves = []
    count = 0
    pending = [(lo, hi, *base, *alt, bound, depth)]
    while pending:
        left, right, b0, b1, c0, c1, parent, remaining = pending.pop()
        mid = (left+right)/2
        bm, cm = (b0+b1)/2, (c0+c1)/2
        value = math.hypot(*cm)-math.hypot(*bm)
        count += 1
        if value > observed:
            observed, at = value, mid
        for l,r,b,d,c,e in ((left,mid,b0,bm,c0,cm),(mid,right,bm,b1,cm,c1)):
            # Every baseline vector lies within half the segment length of its midpoint.
            lower = max(0., math.hypot(*((b+d)/2))-math.hypot(*((d-b)/2)))
            upper = min(parent, max(math.hypot(*c), math.hypot(*e))-lower)
            # A unit-vector projection is an affine lower bound on the baseline norm.
            # Subtracting it from the candidate norm gives a convex upper envelope.
            direction = (b+d)/2
            length = math.hypot(*direction)
            if length:
                direction = direction / length
                upper = min(upper, max(math.hypot(*c)-float(b @ direction),
                                       math.hypot(*e)-float(d @ direction)))
            scale = max(math.hypot(*v) for v in (b,d,c,e))
            upper = min(parent, upper + 16*math.ulp(scale))
            if upper <= limit or observed > limit or remaining == 1:
                leaves.append((upper,l,r))
            else:
                pending.append((l,r,b,d,c,e,upper,remaining-1))
    upper,l,r = max(leaves, key=lambda item:item[0])
    return dict(increase_m=observed, payload_kg=at), dict(bound_m=upper, payload_interval_kg=[l,r]), count


def _paired_service_bounds(samples, masses, limits, refinement_depth=0):
    stress = bending = observed = None
    evaluations = 0
    for endpoint, (low, high) in samples.items():
        for pose, links in low["baseline"]["root_corner_stresses_pa"].items():
            for link, corners in links.items():
                for corner, a in corners.items():
                    b = high["baseline"]["root_corner_stresses_pa"][pose][link][corner]
                    c = low["candidate"]["root_corner_stresses_pa"][pose][link][corner]
                    d = high["candidate"]["root_corner_stresses_pa"][pose][link][corner]
                    # Split at the baseline zero. On either side the difference is convex.
                    sites = [0., 1.]
                    if min(a,b) < 0 < max(a,b):
                        sites.append(a / (a-b))
                    for t in sites:
                        delta = abs((1-t)*c+t*d) - abs((1-t)*a+t*b)
                        if stress is None or delta > stress["increase_pa"]:
                            stress = dict(endpoint=endpoint, pose=pose, link=link, corner=corner,
                                          payload_kg=(1-t)*masses[0]+t*masses[1], increase_pa=delta)
            base, alt = ([np.asarray(sample[design]["tool_bending"]["poses"][pose]["total_world_m"])
                          for sample in (low, high)] for design in ("baseline","candidate"))
            point, bound, count = _bending_interval(base, alt, masses, limits[1], refinement_depth)
            evaluations += count
            if bending is None or bound["bound_m"] > bending["bound_m"]:
                bending = dict(endpoint=endpoint, pose=pose, **bound)
            if observed is None or point["increase_m"] > observed["increase_m"]:
                observed = dict(endpoint=endpoint, pose=pose, **point)
    if stress["increase_pa"] > limits[0] or observed["increase_m"] > limits[1]:
        status = "witnessed_exceedance"
    elif bending["bound_m"] > limits[1]:
        status = "inconclusive_bending_bound"
    else:
        status = "within_limits"
    return dict(status=status, passes=status == "within_limits", root_stress_maximum=stress,
                bending_upper_bound=bending, bending_observed=observed, refinement_depth=refinement_depth,
                bending_midpoint_evaluations=evaluations)


def select_walls(upper_walls_m, forearm_walls_m, stress_limit_pa, tool_limit_m, limits_nm, *,
                 target_kg=SPEC.payload_kg, tool_mass_kg=0., tool_com_m=(0., 0., 0.), payload_com_m=(0., 0., 0.), waypoints=None,
                 wall_undersize_m=(0., 0.), joint_stiffness_nm_rad=None, tool_rotation_limit_rad=None, beam_axial_limit_m=None, beam_axial_capacity=False, capacity_root_stress=False, capacity_torsional_shear=False, capacity_von_mises=False, capacity_column=False, capacity_plate=False,
                 pointing_axis=None, pointing_limit_rad=None, standoff_m=None, target_offset_limit_m=None,
                 standoff_range_m=None, tube_torsion=False, torsional_shear_limit_pa=None, von_mises_limit_pa=None,
                 principal_tension_limit_pa=None, principal_compression_limit_pa=None,
                 root_tension_limit_pa=None, root_compression_limit_pa=None,
                 buckling_k_factors=None, buckling_min_factor=None, buckling_model="euler",
                 column_compressive_yield_pa=None, plate_buckling_k=None, plate_proportional_limit_pa=None, plate_min_factor=1.,
                 include_joint_requirements=False, report_holding_torques=False, report_root_corners=False, required_reserve_kg=0., link_mass_budget_kg=None,
                 selection_objective="min-mass", paired_increase_limits=None, paired_bending_depth=0, min_stress_displacement_headroom=0., compare_frontier_torques=False,
                 holding_rating_reserve=None, holding_rating_candidates=None, shared_rating_joints=None,
                 elastic_play_spans=None, elastic_play_limit_m=None, elastic_play_capacity=False, service_payload_range_kg=None):
    """Compare catalog pairs at fixed outer dimensions, payload, tool and sampled poses."""
    if type(paired_bending_depth) is not int or not 0 <= paired_bending_depth <= 10:
        raise ValueError("Paired bending depth must be an integer from 0 through 10")
    if paired_bending_depth and (paired_increase_limits is None or service_payload_range_kg is None):
        raise ValueError("Paired bending refinement needs increase limits and a service payload range")
    if paired_increase_limits is not None and (len(paired_increase_limits) != 2 or any(
            type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in paired_increase_limits)):
        raise ValueError("Paired increase limits require finite nonnegative root stress (Pa) and tool bending (m)")
    if service_payload_range_kg is not None:
        if (len(service_payload_range_kg) != 2 or any(type(v) not in (int,float) or not math.isfinite(v)
                for v in service_payload_range_kg) or not 0 <= service_payload_range_kg[0] <= service_payload_range_kg[1]):
            raise ValueError("Service payload range requires finite nonnegative MIN and MAX in ascending order")
        elastic_play_capacity = True
    if shared_rating_joints is not None and not holding_rating_candidates:
        raise ValueError("Shared holding rating requires candidate ratings for the requested joints")
    if holding_rating_candidates and holding_rating_reserve is None:
        holding_rating_reserve = 0.
    if holding_rating_reserve is not None:
        if (isinstance(holding_rating_reserve, bool) or not math.isfinite(holding_rating_reserve)
                or not 0 <= holding_rating_reserve < 1):
            raise ValueError("Holding rating reserve must be a finite fraction from 0 up to, but excluding, 1")
        compare_frontier_torques = True
    if (isinstance(min_stress_displacement_headroom, bool) or not math.isfinite(min_stress_displacement_headroom)
            or not 0 <= min_stress_displacement_headroom <= 1):
        raise ValueError("Minimum stress/displacement headroom must be a finite fraction from 0 to 1")
    if selection_objective not in ("min-mass", "min-worst-displacement", "max-symmetric-payload"):
        raise ValueError("Unknown wall selection objective")
    if capacity_torsional_shear and torsional_shear_limit_pa is None:
        raise ValueError("Full-interval torsional shear requires a torsional shear allowable")
    if capacity_von_mises and von_mises_limit_pa is None:
        raise ValueError("Full-interval von Mises stress requires a von Mises allowable")
    if capacity_plate and plate_buckling_k is None:
        raise ValueError("Full-interval plate buckling requires plate coefficient and proportional limit")
    if capacity_column and buckling_k_factors is None:
        raise ValueError("Full-interval column screening requires buckling K factors")
    if selection_objective == "max-symmetric-payload" or capacity_root_stress or capacity_torsional_shear or capacity_von_mises or capacity_column or capacity_plate:
        beam_axial_capacity = True
    if link_mass_budget_kg is not None and (not math.isfinite(link_mass_budget_kg) or link_mass_budget_kg < 0):
        raise ValueError("Link mass budget must be finite and nonnegative in kg")
    if not math.isfinite(required_reserve_kg) or required_reserve_kg < 0:
        raise ValueError("Required payload reserve must be finite and nonnegative")
    if required_reserve_kg and not math.isfinite(target_kg + required_reserve_kg):
        raise ValueError("Target plus required reserve must be finite")
    if any(not math.isfinite(x) or x <= 0 for x in (stress_limit_pa, tool_limit_m)):
        raise ValueError("Supply positive finite allowable stress and displacement limits")
    if torsional_shear_limit_pa is not None and (not math.isfinite(torsional_shear_limit_pa) or torsional_shear_limit_pa < 0):
        raise ValueError("Supply a finite nonnegative torsional shear stress limit in pascals")
    if von_mises_limit_pa is not None and (not math.isfinite(von_mises_limit_pa) or von_mises_limit_pa < 0):
        raise ValueError("Supply a finite nonnegative von Mises allowable in pascals")
    normal_limits = {key: value for key, value in (("tension", root_tension_limit_pa),
                     ("compression", root_compression_limit_pa)) if value is not None}
    if any(not math.isfinite(v) or v < 0 for v in normal_limits.values()):
        raise ValueError("Root normal allowables must be finite nonnegative stress magnitudes")
    principal_limits = {key: limit for key, limit in (("tension", principal_tension_limit_pa),
                        ("compression", principal_compression_limit_pa)) if limit is not None}
    if any(not math.isfinite(v) or v < 0 for v in principal_limits.values()):
        raise ValueError("Principal stress limits must be finite nonnegative magnitudes in pascals")
    if type(plate_min_factor) not in (int,float) or not math.isfinite(plate_min_factor) or plate_min_factor < 1.:
        raise ValueError("Plate design factor must be finite and at least one")
    if plate_min_factor != 1. and plate_buckling_k is None:
        raise ValueError("Plate design factor requires an enabled plate buckling check")
    if (plate_buckling_k is None) != (plate_proportional_limit_pa is None):
        raise ValueError("Supply both plate buckling coefficient and compressive proportional limit")
    if plate_buckling_k is not None and any(not math.isfinite(v) or v <= 0 for v in
                                            (plate_buckling_k, plate_proportional_limit_pa)):
        raise ValueError("Plate buckling coefficient and proportional limit must be positive and finite")
    evaluate_torsion = tube_torsion or torsional_shear_limit_pa is not None or von_mises_limit_pa is not None or bool(principal_limits)
    if tool_rotation_limit_rad is not None and (not math.isfinite(tool_rotation_limit_rad) or tool_rotation_limit_rad < 0):
        raise ValueError("Supply a finite nonnegative allowable tool rotation in radians")
    distances = ()
    if standoff_range_m is not None:
        if standoff_m is not None or len(standoff_range_m) != 2:
            raise ValueError("Supply one standoff or a two-endpoint standoff range")
        near, far = standoff_range_m
        if not (math.isfinite(near) and math.isfinite(far) and 0 <= near <= far):
            raise ValueError("Standoff range must have finite ordered nonnegative endpoints")
        distances = (near,) if near == far else (near, far)
    elif standoff_m is not None:
        if not math.isfinite(standoff_m) or standoff_m < 0:
            raise ValueError("Target plane standoff must be finite and nonnegative")
        distances = (standoff_m,)
    if bool(distances) != (target_offset_limit_m is not None):
        raise ValueError("Supply both target plane standoff and lateral offset limit")
    if distances and (not math.isfinite(target_offset_limit_m) or target_offset_limit_m < 0):
        raise ValueError("Target plane standoff offset limit must be finite and nonnegative")
    if (pointing_axis is not None) != (pointing_limit_rad is not None or bool(distances)):
        raise ValueError("Supply a pointing axis with an angular or target plane limit")
    if pointing_axis is not None:
        axis = np.asarray(pointing_axis, dtype=float)
        if axis.shape != (3,) or not np.isfinite(axis).all() or not np.any(axis):
            raise ValueError("Supply a finite nonzero three-component pointing axis")
        if pointing_limit_rad is not None and (not math.isfinite(pointing_limit_rad) or pointing_limit_rad < 0):
            raise ValueError("Supply a finite nonnegative pointing limit in radians")
        # Scale first so very large or small direction vectors normalize safely.
        axis = axis / np.max(np.abs(axis))
        axis /= math.hypot(*axis)
    if joint_stiffness_nm_rad is not None and len(joint_stiffness_nm_rad) != SPEC.degrees_of_freedom:
        raise ValueError("Expected six joint stiffnesses in N m/rad")
    if buckling_model not in ("euler", "johnson-euler"):
        raise ValueError("Unknown buckling model")
    if column_compressive_yield_pa is not None and (not math.isfinite(column_compressive_yield_pa) or column_compressive_yield_pa <= 0):
        raise ValueError("Column compressive yield must be positive and finite")
    if buckling_k_factors is not None:
        if len(buckling_k_factors) != 2 or any(not math.isfinite(k) or k <= 0 for k in buckling_k_factors):
            raise ValueError("Supply positive finite buckling K factors for the upper arm and forearm")
        if buckling_min_factor is None:
            buckling_min_factor = 1.
        if not math.isfinite(buckling_min_factor) or buckling_min_factor < 1:
            raise ValueError("Minimum buckling load factor must be finite and at least one")
        material = get_material(SPEC.materials["link"])
    elif buckling_min_factor is not None or buckling_model != "euler" or column_compressive_yield_pa is not None:
        raise ValueError("Supply explicit buckling K factors with the requested load factor")
    if plate_buckling_k is not None:
        plate_material = get_material(SPEC.materials["link"])
    sections = starting_sections()
    upper = _gauges(upper_walls_m, sections["upper_arm"])
    forearm = _gauges(forearm_walls_m, sections["forearm"])
    if len(wall_undersize_m) != 2 or any(not math.isfinite(w) or w < 0 for w in wall_undersize_m):
        raise ValueError("Supply finite nonnegative wall undersizes for upper arm and forearm")
    du, df = wall_undersize_m
    if du >= min(upper) or df >= min(forearm):
        raise ValueError("Wall undersize must leave positive thickness for every candidate")

    displacement_model = ("tool_with_tube_torsion" if tube_torsion else
                          "tool_with_joint_compliance" if joint_stiffness_nm_rad is not None else "tool_bending")

    play = _pose_play(default_waypoints() if waypoints is None else waypoints, elastic_play_spans, elastic_play_limit_m)

    if elastic_play_capacity and not play:
        raise ValueError("Elastic-play capacity requires a joint play span and combined allowance")
    play_capacity = ({name:r["continuous_play_upper_bound"]["error_m"] for name,r in play.items()},
                     elastic_play_limit_m) if elastic_play_capacity else None

    def evaluate(a, b, payload_kg, compute_capacity):
        overrides = {"upper_arm": replace(sections["upper_arm"], wall_thickness_m=a),
                     "forearm": replace(sections["forearm"], wall_thickness_m=b)}
        sample = screen(limits_nm, target_kg=payload_kg, tool_mass_kg=tool_mass_kg, tool_com_m=tool_com_m,
                        compare_structural_response=paired_increase_limits is not None,
                        payload_com_m=payload_com_m, section_overrides=overrides, waypoints=waypoints, joint_stiffness_nm_rad=joint_stiffness_nm_rad,
                        report_tube_torsion=evaluate_torsion or plate_buckling_k is not None,
                        candidate_capacity_check=(displacement_model, tool_limit_m) if include_joint_requirements or elastic_play_capacity else None,
                        candidate_root_stress_limit_pa=stress_limit_pa if include_joint_requirements or elastic_play_capacity else None,
                        candidate_play_capacity=play_capacity,
                        root_normal_limits=normal_limits, report_root_corners=report_root_corners, report_holding_torques=report_holding_torques, beam_axial_limit_m=beam_axial_limit_m,
                        beam_axial_capacity=compute_capacity,
                        beam_axial_stress_limit_pa=stress_limit_pa if compute_capacity and capacity_root_stress else None,
                        beam_axial_shear_limit_pa=torsional_shear_limit_pa if compute_capacity and capacity_torsional_shear else None,
                        beam_axial_von_mises_limit_pa=von_mises_limit_pa if compute_capacity and capacity_von_mises else None,
                        report_column_loads=compute_capacity and capacity_column, report_plate_loads=compute_capacity and capacity_plate)
        design = sample["candidate"]
        stresses = design["beam_peaks"]
        governing = max(stresses, key=lambda link: stresses[link]["root_normal_stress_pa"])
        stress = stresses[governing]["root_normal_stress_pa"]
        bending = design["tool_bending"]
        response = design[displacement_model]
        displacement_ok = response["peak_m"] <= tool_limit_m
        passed = stress <= stress_limit_pa and displacement_ok and design["target_within_static_limits"]
        row = dict(upper_wall_m=a, forearm_wall_m=b, arm_link_mass_kg=design["link_mass_kg"],
                   peak_root_stress_pa=stress, stress_link=governing,
                   stress_pose=stresses[governing]["root_normal_stress_pa_pose"],
                   peak_tool_bending_m=bending["peak_m"], bending_pose=bending["peak_pose"],
                   peak_tool_displacement_m=response["peak_m"], displacement_pose=response["peak_pose"],
                   displacement_passes=displacement_ok,
                   stress_passes=stress <= stress_limit_pa, bending_passes=bending["peak_m"] <= tool_limit_m,
                   torque_passes=design["target_within_static_limits"], passes=passed)
        if paired_increase_limits is not None:
            pair = sample["paired_structural_response"]
            link, paired_stress = max(pair["root_stress_by_link"].items(), key=lambda item:item[1]["delta_magnitude_pa"])
            paired_bending = pair["tool_bending"]
            row["paired_increase_checks"] = dict(
                root_stress=dict(**paired_stress, link=link, limit_pa=paired_increase_limits[0],
                                 passes=paired_stress["delta_magnitude_pa"] <= paired_increase_limits[0]),
                tool_bending=dict(**paired_bending, limit_m=paired_increase_limits[1],
                                  passes=paired_bending["delta_m"] <= paired_increase_limits[1]))
            row["passes"] &= all(point["passes"] for point in row["paired_increase_checks"].values())
        if elastic_play_capacity:
            row["elastic_play_payload_interval"] = design["elastic_play_payload_interval"]
        if play:
            budget = _elastic_play_budget(response, play, elastic_play_limit_m)
            row["elastic_backlash_budget"] = budget
            row["passes"] = row["passes"] and budget["verdict"] == "bounded_within_limit"
        if min_stress_displacement_headroom:
            fractions = dict(stress=_fractional_headroom(stress/stress_limit_pa),
                             displacement=_fractional_headroom(response["peak_m"]/tool_limit_m))
            row["stress_displacement_headroom"] = dict(required=min_stress_displacement_headroom, fractions=fractions)
            row["passes"] = row["passes"] and min(fractions.values()) >= min_stress_displacement_headroom
        if compute_capacity:
            row["beam_axial_payload_interval"] = design["beam_axial_payload_interval"]
        if beam_axial_limit_m is not None:
            strain = design["tool_with_beam_axial_strain"]
            row.update(peak_beam_axial_displacement_m=strain["peak_m"], beam_axial_pose=strain["peak_pose"],
                       beam_axial_passes=strain["passes"], passes=row["passes"] and strain["passes"])
        if report_root_corners:
            row["root_corner_stresses_pa"] = design["root_corner_stresses_pa"]
            if "root_stress_sensitivity" in design:
                row["root_stress_sensitivity"] = design["root_stress_sensitivity"]
        for mode, limit in normal_limits.items():
            sign = 1 if mode == "tension" else -1
            value, name, link, corner = max(
                ((value, name, link, corner) for name, links in design["root_corner_stresses_pa"].items()
                 for link, corners in links.items() for corner, value in corners.items()),
                key=lambda item: sign*item[0])
            demand = max(0., sign*value)
            row["root_normal_"+mode] = dict(signed_pa=value, demand_pa=demand, pose=name, link=link, corner=corner,
                                            spare_pa=limit-demand, passes=demand <= limit)
            row["passes"] = row["passes"] and demand <= limit
        if report_holding_torques:
            row["holding_torques_nm"] = design["holding_torques_nm"]
        if include_joint_requirements or compare_frontier_torques:
            row["joint_requirements"] = design["joint_requirements"]
        if include_joint_requirements:
            row["combined_payload_bounds"] = design["combined_payload_interval"]
            row["stress_combined_payload_bounds"] = design["root_stress_combined_interval"]
            row["torque_payload_bounds"] = {k: design[k] for k in (
                "min_payload_kg", "max_payload_kg", "min_limiting_joint", "limiting_joint")}
        if not row["torque_passes"]:
            row["overloaded_joints"] = [joint for joint in design["joint_requirements"] if joint["spare_nm"] < 0]
        if buckling_k_factors is not None:
            columns = {}
            for link, length, k in zip(("upper_arm", "forearm"), (SPEC.upper_arm_m, SPEC.forearm_m),
                                       buckling_k_factors, strict=True):
                peak = stresses[link]
                check = _column_check(overrides[link], material, length, k, peak["root_axial_compression_n"],
                                      buckling_min_factor, buckling_model, column_compressive_yield_pa)
                check["pose"] = peak["root_axial_compression_n_pose"] if check["compression_n"] else None
                columns[link] = check
            if compute_capacity and capacity_column:
                row["beam_axial_payload_interval"] = _column_payload_interval(row["beam_axial_payload_interval"],
                        columns, design["column_compression_affine"], buckling_min_factor, payload_kg)
            row["columns"] = columns
            row["buckling_qualifies"] = all(col["qualifies"] for col in columns.values())
            row["passes"] = row["passes"] and row["buckling_qualifies"]
        if plate_buckling_k is not None:
            faces = {}
            for pose, point in design["tool_with_tube_torsion"]["poses"].items():
                for link, tube in point["tubes"].items():
                    checks = _plate_checks(overrides[link], tube, plate_material, plate_buckling_k,
                                           plate_proportional_limit_pa, plate_min_factor)
                    for face, check in checks.items():
                        name = f"{link}:{face}"
                        if name not in faces or check["compression_pa"] > faces[name]["compression_pa"]:
                            faces[name] = dict(**check, pose=pose)
            if compute_capacity and capacity_plate:
                row["beam_axial_payload_interval"] = _plate_interval(row["beam_axial_payload_interval"],overrides,faces,
                        design["plate_stress_cases"], plate_proportional_limit_pa, payload_kg)
            row["root_plates"] = faces
            row["plate_qualifies"] = all(check["qualifies"] for check in faces.values())
            row["passes"] = row["passes"] and row["plate_qualifies"]
        if evaluate_torsion:
            torsion = design["tool_with_tube_torsion"]["poses"]
            row["tube_torsion_by_pose"] = {pose: point["tubes"] for pose, point in torsion.items()}
        if torsional_shear_limit_pa is not None:
            shear, pose, link = max(
                ((tube["shear_stress_pa"], pose, link) for pose, tubes in row["tube_torsion_by_pose"].items()
                 for link, tube in tubes.items()), key=lambda point: abs(point[0]))
            row.update(peak_torsional_shear_pa=abs(shear), signed_torsional_shear_pa=shear,
                       shear_pose=pose, shear_link=link, shear_passes=abs(shear) <= torsional_shear_limit_pa)
            row["passes"] = row["passes"] and row["shear_passes"]
        if von_mises_limit_pa is not None:
            pose, link, tube = max(
                ((pose, link, tube) for pose, tubes in row["tube_torsion_by_pose"].items()
                 for link, tube in tubes.items()), key=lambda point: point[2]["root_von_mises_pa"])
            vm = tube["root_von_mises_pa"]
            row.update(peak_root_von_mises_pa=vm, von_mises_pose=pose, von_mises_link=link,
                       von_mises_normal_pa=tube["root_normal_stress_pa"], von_mises_shear_pa=tube["shear_stress_pa"],
                       von_mises_passes=vm <= von_mises_limit_pa)
            row["passes"] = row["passes"] and row["von_mises_passes"]
        for key, limit in principal_limits.items():
            field = f"principal_{key}_pa"
            pose, link, tube = max(
                ((pose, link, tube) for pose, tubes in row["tube_torsion_by_pose"].items()
                 for link, tube in tubes.items()), key=lambda point: abs(point[2][field]))
            demand = tube[field]
            row[f"principal_{key}"] = dict(signed_pa=demand, pose=pose, link=link,
                                            spare_pa=limit-abs(demand), passes=abs(demand) <= limit)
            row["passes"] = row["passes"] and abs(demand) <= limit
        if tool_rotation_limit_rad is not None:
            magnitudes = {name: math.hypot(*r["rotation_world_rad"]) for name, r in response["poses"].items()}
            pose = max(magnitudes, key=magnitudes.get)
            angle = magnitudes[pose]
            row.update(peak_tool_rotation_rad=angle, rotation_pose=pose,
                       rotation_world_rad=response["poses"][pose]["rotation_world_rad"],
                       rotation_passes=angle <= tool_rotation_limit_rad,
                       passes=row["passes"] and angle <= tool_rotation_limit_rad)
        if pointing_limit_rad is not None:
            angles = {name: math.hypot(*np.cross(r["rotation_tool_rad"], axis))
                      for name, r in response["poses"].items()}
            pose = max(angles, key=angles.get)
            row.update(peak_pointing_error_rad=angles[pose], pointing_pose=pose,
                       pointing_passes=angles[pose] <= pointing_limit_rad)
            row["passes"] = row["passes"] and row["pointing_passes"]
        if distances:
            offsets = {}
            for name, r in response["poses"].items():
                translation = np.asarray(r["displacement_tool_m"])
                lateral = translation - (translation @ axis) * axis
                slope = np.cross(r["rotation_tool_rad"], axis)
                # A norm of an affine function is convex in distance.
                for distance in distances:
                    offsets[name, distance] = lateral + distance * slope
            pose, distance = max(offsets, key=lambda key: math.hypot(*offsets[key]))
            offset = offsets[pose, distance]
            error = math.hypot(*offset)
            row.update(peak_target_offset_m=error, target_pose=pose, governing_standoff_m=distance,
                       target_offset_tool_m=offset.tolist(), target_passes=error <= target_offset_limit_m)
            row["passes"] = row["passes"] and row["target_passes"]
        return row, sample

    def evaluate_pair(a, b, payload_kg, compute_capacity=False):
        nominal, sample = evaluate(a, b, payload_kg, compute_capacity)
        row = nominal.copy()
        if du or df:
            endpoints = {"nominal": nominal}
            if du:
                endpoints["upper_reduced"] = evaluate(a - du, b, payload_kg, compute_capacity)[0]
            if df:
                endpoints["forearm_reduced"] = evaluate(a, b - df, payload_kg, compute_capacity)[0]
            if du and df:
                endpoints["both_reduced"] = evaluate(a - du, b - df, payload_kg, compute_capacity)[0]
            row["endpoints"] = endpoints
            row["failed_endpoints"] = [name for name, point in endpoints.items() if not point["passes"]]
            for flag in ("stress_passes", "bending_passes", "displacement_passes", "torque_passes"):
                row[flag] = all(point[flag] for point in endpoints.values())
            if beam_axial_limit_m is not None:
                corner = max(endpoints, key=lambda name:endpoints[name]["peak_beam_axial_displacement_m"])
                for key in ("peak_beam_axial_displacement_m", "beam_axial_pose", "beam_axial_passes"):
                    row[key] = endpoints[corner][key]
            if tool_rotation_limit_rad is not None:
                row["rotation_passes"] = all(point["rotation_passes"] for point in endpoints.values())
            if pointing_limit_rad is not None:
                row["pointing_passes"] = all(point["pointing_passes"] for point in endpoints.values())
            if distances:
                row["target_passes"] = all(point["target_passes"] for point in endpoints.values())
            if torsional_shear_limit_pa is not None:
                corner = max(endpoints, key=lambda name: endpoints[name]["peak_torsional_shear_pa"])
                row["governing_shear_endpoint"] = corner
                row["shear_passes"] = endpoints[corner]["shear_passes"]
            if von_mises_limit_pa is not None:
                corner = max(endpoints, key=lambda name: endpoints[name]["peak_root_von_mises_pa"])
                row["governing_von_mises_endpoint"] = corner
                row["von_mises_passes"] = endpoints[corner]["von_mises_passes"]
            for mode in normal_limits:
                field = "root_normal_" + mode
                corner = max(endpoints, key=lambda name: endpoints[name][field]["demand_pa"])
                row[field] = {**endpoints[corner][field], "endpoint": corner}
            for key in principal_limits:
                field = f"principal_{key}"
                corner = max(endpoints, key=lambda name: abs(endpoints[name][field]["signed_pa"]))
                row[field] = {**endpoints[corner][field], "endpoint": corner}
            if buckling_k_factors is not None:
                row["buckling_qualifies"] = all(point["buckling_qualifies"] for point in endpoints.values())
            if plate_buckling_k is not None:
                row["plate_qualifies"] = all(point["plate_qualifies"] for point in endpoints.values())
            row["passes"] = not row["failed_endpoints"]
        if elastic_play_capacity:
            row["wall_endpoint_elastic_play_payload_interval"] = _wall_axial_interval(
                    row.get("endpoints", {"nominal":nominal}), target_kg, required_reserve_kg, "elastic_play_payload_interval")
        if compute_capacity:
            row["wall_endpoint_axial_payload_interval"] = _wall_axial_interval(
                row.get("endpoints", {"nominal":nominal}), target_kg, required_reserve_kg)
            if capacity_plate:
                row["wall_endpoint_axial_payload_interval"]["plate_model"] = dict(k=plate_buckling_k, proportional_limit_pa=plate_proportional_limit_pa, design_factor=plate_min_factor)
            if capacity_column:
                row["wall_endpoint_axial_payload_interval"]["column_model"] = dict(model=buckling_model,
                        k_factors=list(buckling_k_factors), min_factor=buckling_min_factor)
            if capacity_von_mises:
                row["wall_endpoint_axial_payload_interval"]["von_mises_allowable_pa"] = von_mises_limit_pa
            if capacity_torsional_shear:
                row["wall_endpoint_axial_payload_interval"]["torsional_shear_allowable_pa"] = torsional_shear_limit_pa
            if capacity_root_stress:
                row["wall_endpoint_axial_payload_interval"]["root_normal_allowables_pa"] = nominal["beam_axial_payload_interval"]["root_normal_allowables_pa"]
        return row, sample

    rows = []
    for a, b in product(upper, forearm):
        row, sample = evaluate_pair(a, b, target_kg, beam_axial_capacity)
        if required_reserve_kg:
            reserve, _ = evaluate_pair(a, b, target_kg + required_reserve_kg)
            row["target_payload_passes"] = row["passes"]
            row["reserve_case"] = reserve
            row["passes"] = row["target_payload_passes"] and reserve["passes"]
        if play:
            case, mass, endpoint, point = max(_load_endpoints(row, target_kg, required_reserve_kg, None),
                    key=lambda entry:entry[3]["elastic_backlash_budget"]["peak_bound_m"])
            budget = point["elastic_backlash_budget"]
            row["governing_elastic_backlash"] = dict(load_case=case, payload_kg=mass, endpoint=endpoint,
                    pose=budget["governing_pose"], bound_m=budget["peak_bound_m"], headroom_m=budget["bound_headroom_m"])
        if beam_axial_limit_m is not None:
            loads = [("target", target_kg, row)]
            if required_reserve_kg:
                loads.append(("reserve", target_kg + required_reserve_kg, row["reserve_case"]))
            demand, load, mass, endpoint, point = max(
                ((point["peak_beam_axial_displacement_m"], load, mass, endpoint, point)
                 for load, mass, case in loads for endpoint, point in case.get("endpoints", {"nominal":case}).items()),
                key=lambda entry:entry[0])
            row["governing_beam_axial"] = dict(demand_m=demand, spare_m=beam_axial_limit_m-demand,
                    passes=demand <= beam_axial_limit_m, load_case=load, payload_kg=mass, endpoint=endpoint,
                    upper_wall_m=point["upper_wall_m"], forearm_wall_m=point["forearm_wall_m"],
                    pose=point["beam_axial_pose"], joints_rad=sample["poses_rad"][point["beam_axial_pose"]])
        if service_payload_range_kg is not None:
            span = row["wall_endpoint_elastic_play_payload_interval"]
            gate = _service_range_check(span, *service_payload_range_kg)
            if paired_increase_limits is not None:
                samples = {}
                for name, point in row.get("endpoints", {"nominal":row}).items():
                    overrides = {link:replace(sections[link], wall_thickness_m=point[key])
                                 for link,key in (("upper_arm","upper_wall_m"),("forearm","forearm_wall_m"))}
                    ends = {mass:screen(limits_nm, target_kg=mass, tool_mass_kg=tool_mass_kg, tool_com_m=tool_com_m,
                                        payload_com_m=payload_com_m, waypoints=waypoints, section_overrides=overrides,
                                        report_root_corners=True) for mass in dict.fromkeys(service_payload_range_kg)}
                    samples[name] = [ends[mass] for mass in service_payload_range_kg]
                paired = _paired_service_bounds(samples, service_payload_range_kg, paired_increase_limits, paired_bending_depth)
                gate["paired_increase_check"] = paired
                if not paired["passes"]:
                    gate["passes"] = False
                    gate["uncovered"].append(dict(side="paired_increase", reason=paired["status"]))
            row["service_payload_range"] = gate
            row["passes"] = row["passes"] and gate["passes"]
        if link_mass_budget_kg is not None:
            row["load_cases_pass"] = row["passes"]
            row["mass_budget_spare_kg"] = link_mass_budget_kg - row["arm_link_mass_kg"]
            row["passes"] = row["load_cases_pass"] and row["mass_budget_spare_kg"] >= 0
        if selection_objective == "max-symmetric-payload":
            row["payload_tolerance"] = _payload_tolerance(row["wall_endpoint_axial_payload_interval"],target_kg)
        rows.append(row)
    frontier = _mass_displacement_frontier(rows, target_kg, required_reserve_kg)
    best = _select_candidate(rows, frontier, selection_objective)
    report = dict(selected=best, candidates=rows, allowable_root_stress_pa=stress_limit_pa,
                allowable_tool_displacement_m=tool_limit_m, target_kg=target_kg, tool_mass_kg=tool_mass_kg,
                tool_com_m=list(tool_com_m), payload_com_m=list(payload_com_m), poses_rad=sample["poses_rad"], torque_margin=sample["margin"],
                torque_limits_nm=sample["limits_nm"], wall_undersize_m=list(wall_undersize_m))
    if paired_increase_limits is not None:
        report["paired_increase_limits"] = dict(stress_pa=paired_increase_limits[0], bending_m=paired_increase_limits[1],
                                                reference="nominal starting sections at the same load and pose")
        if best is not None:
            evidence = dict(nominal_stock={k:best[k] for k in ("upper_wall_m","forearm_wall_m","arm_link_mass_kg")},
                            reference_wall_m={name:sections[name].wall_thickness_m for name in ("upper_arm","forearm")},
                            limits=report["paired_increase_limits"], poses_rad=report["poses_rad"],
                            payload_com_m=list(payload_com_m), tool_mass_kg=tool_mass_kg, tool_com_m=list(tool_com_m),
                            wall_undersize_m=list(wall_undersize_m), point_cases=[])
            for case,mass,endpoint,point in _load_endpoints(best, target_kg, required_reserve_kg, None):
                evidence["point_cases"].append(dict(load_case=case, payload_kg=mass, endpoint=endpoint,
                        upper_wall_m=point["upper_wall_m"], forearm_wall_m=point["forearm_wall_m"],
                        **point["paired_increase_checks"]))
            if service_payload_range_kg is not None:
                evidence["service"] = dict(payload_range_kg=list(service_payload_range_kg),
                                           **best["service_payload_range"]["paired_increase_check"])
            best["paired_structural_qualification"] = evidence
    if play:
        report["elastic_backlash_check"] = dict(allowable_m=elastic_play_limit_m, elastic_model=displacement_model,
                                                full_spans_rad=next(iter(play.values()))["full_spans_rad"])
    if min_stress_displacement_headroom:
        report["min_stress_displacement_headroom"] = min_stress_displacement_headroom
    report["qualified_by_stress_displacement_margin"] = _rank_stress_displacement(
        rows, target_kg, required_reserve_kg, stress_limit_pa, tool_limit_m)
    if best is not None:
        baseline = _tool_headroom(best, target_kg, required_reserve_kg, tool_limit_m)
        report["selected_tool_displacement_headroom"] = baseline
        stress = _root_stress_headroom(best, target_kg, required_reserve_kg, stress_limit_pa)
        report["selected_root_normal_stress_headroom"] = stress
        report["selected_stress_displacement_comparison"] = _stress_displacement_comparison(stress, baseline)
        if du or df:
            fixed = {}
            fixed_stress = {}
            for link, undersize, other_endpoint in (("upper_arm", du, "forearm_reduced"),
                                                    ("forearm", df, "upper_reduced")):
                if undersize:
                    headroom = _tool_headroom(best, target_kg, required_reserve_kg, tool_limit_m,
                                              endpoints={"nominal", other_endpoint})
                    fixed[link] = dict(**headroom, reduction_m=baseline["demand_m"] - headroom["demand_m"])
                    root = _root_stress_headroom(best, target_kg, required_reserve_kg, stress_limit_pa,
                                                 {"nominal", other_endpoint})
                    fixed_stress[link] = dict(**root, reduction_pa=stress["demand_pa"] - root["demand_pa"])
            report["selected_root_normal_stress_with_one_wall_nominal"] = fixed_stress
            report["selected_tool_displacement_with_one_wall_nominal"] = fixed
    if capacity_plate:
        report["payload_interval_plate_buckling"] = True
    if capacity_column:
        report["payload_interval_column_buckling"] = True
    if capacity_von_mises:
        report["payload_interval_von_mises"] = True
    if capacity_torsional_shear:
        report["payload_interval_torsional_shear"] = True
    if capacity_root_stress:
        report["payload_interval_root_stress"] = True
    if beam_axial_limit_m is not None:
        report["allowable_beam_axial_displacement_m"] = beam_axial_limit_m
    if buckling_k_factors is not None:
        report["column_yield_pa"] = material.yield_strength_pa if column_compressive_yield_pa is None else column_compressive_yield_pa
        report["column_yield_source"] = "material yield proxy" if column_compressive_yield_pa is None else "supplied compressive yield"
        report.update(buckling_k_factors=list(buckling_k_factors), buckling_min_factor=buckling_min_factor, buckling_model=buckling_model)
    if plate_buckling_k is not None:
        report.update(plate_buckling_k=plate_buckling_k, plate_proportional_limit_pa=plate_proportional_limit_pa, plate_min_factor=plate_min_factor)
    if normal_limits:
        report["root_normal_allowables_pa"] = normal_limits
    if principal_limits:
        report["principal_allowables_pa"] = principal_limits
    if von_mises_limit_pa is not None:
        report["allowable_root_von_mises_pa"] = von_mises_limit_pa
    if torsional_shear_limit_pa is not None:
        report["allowable_torsional_shear_pa"] = torsional_shear_limit_pa
    if tool_rotation_limit_rad is not None:
        report["allowable_tool_rotation_rad"] = tool_rotation_limit_rad
    if pointing_axis is not None:
        report["pointing_axis_tool"] = axis.tolist()
    if pointing_limit_rad is not None:
        report["allowable_pointing_error_rad"] = pointing_limit_rad
    if distances:
        report["allowable_target_offset_m"] = target_offset_limit_m
        if standoff_range_m is None:
            report["standoff_m"] = standoff_m
        else:
            report["standoff_range_m"] = list(standoff_range_m)
    if joint_stiffness_nm_rad is None:
        report["allowable_tool_bending_m"] = tool_limit_m
        report["displacement_model"] = "tube bending"
    else:
        report["joint_stiffness_nm_rad"] = sample["joint_stiffness_nm_rad"]
        report["displacement_model"] = "tube bending and joint compliance"
    if tube_torsion:
        report.pop("allowable_tool_bending_m", None)
        report["displacement_model"] += " and closed-section tube torsion"
    report["tradeoffs"] = [_tradeoff(row, report) for row in rows]
    report["mass_displacement_frontier"] = frontier
    report["selection_objective"] = selection_objective
    if best is not None and selection_objective == "max-symmetric-payload":
        stock = {key:best[key] for key in ("upper_wall_m","forearm_wall_m","arm_link_mass_kg")}
        report["selection_result"] = dict(**stock, objective=selection_objective, **best["payload_tolerance"])
        best["selection_result"] = report["selection_result"]
    if best is not None and selection_objective == "min-worst-displacement":
        report["selection_result"] = next(p for p in frontier if (p["upper_wall_m"], p["forearm_wall_m"]) ==
                                          (best["upper_wall_m"], best["forearm_wall_m"]))
        best["selection_result"] = report["selection_result"]
    if required_reserve_kg:
        report.update(required_reserve_kg=required_reserve_kg, reserve_case_payload_kg=target_kg + required_reserve_kg)
        for row, summary in zip(rows, report["tradeoffs"]):
            for finding in summary["findings"]:
                finding["payload_kg"] = target_kg
                finding["load_case"] = "target"
            extra = _tradeoff(row["reserve_case"], report)["findings"]
            summary.update(target_payload_passes=row["target_payload_passes"], reserve_passes=row["reserve_case"]["passes"])
            summary["findings"].extend(dict(f, payload_kg=target_kg+required_reserve_kg, load_case="reserve") for f in extra)
    if service_payload_range_kg is not None:
        report["service_payload_range_kg"] = list(service_payload_range_kg)
        tradeoffs = []
        for row, summary in zip(rows, report["tradeoffs"]):
            gate = row["service_payload_range"]
            if not gate["passes"]:
                summary["findings"].append(dict(check="service_payload_range", kind="interval_not_covered",
                                                uncovered=gate["uncovered"]))
            elif row["passes"] and row.get("payload_tolerance", True) is not None:
                span = row["wall_endpoint_elastic_play_payload_interval"]
                high = span["max_payload_kg"]
                stock = {k:row[k] for k in ("upper_wall_m","forearm_wall_m","arm_link_mass_kg")}
                tradeoffs.append(dict(**stock, max_payload_kg=high,
                        extra_payload_kg=None if high is None else high-service_payload_range_kg[1],
                        upper_witness=span["upper_witness"]))
        report["service_payload_headroom_frontier"] = _mass_frontier(tradeoffs, lambda p:
                -math.inf if p["extra_payload_kg"] is None else -p["extra_payload_kg"])
    if link_mass_budget_kg is not None:
        load_qualified = [r for r in rows if r["load_cases_pass"] and r.get("payload_tolerance", True) is not None]
        lightest = min(load_qualified, key=lambda r: r["arm_link_mass_kg"], default=None)
        report["link_mass_budget"] = dict(limit_kg=link_mass_budget_kg, load_qualified_count=len(load_qualified),
                minimum_shortfall_kg=None if lightest is None else max(0., -lightest["mass_budget_spare_kg"]),
                lightest_load_qualified=None if lightest is None else {
                    key: lightest[key] for key in ("upper_wall_m", "forearm_wall_m", "arm_link_mass_kg")})
        if lightest is not None and lightest["mass_budget_spare_kg"] < 0:
            report["link_mass_budget"]["lightest_load_qualified_tool_headroom"] = _tool_headroom(
                lightest, target_kg, required_reserve_kg, tool_limit_m)
        for row, summary in zip(rows, report["tradeoffs"]):
            spare = row["mass_budget_spare_kg"]
            summary.update(load_cases_pass=row["load_cases_pass"], mass_budget_spare_kg=spare)
            if spare < 0:
                summary["findings"].append(dict(check="link_mass_budget", kind="over_limit", location="arm_links",
                        endpoints=["nominal"], witness=dict(endpoint="nominal", pose=None,
                        demand=row["arm_link_mass_kg"], limit=link_mass_budget_kg, excess=-spare, unit="kg")))
    if required_reserve_kg or link_mass_budget_kg is not None:
        report["qualified_by_mass"] = [dict(upper_wall_m=r["upper_wall_m"], forearm_wall_m=r["forearm_wall_m"],
                                             arm_link_mass_kg=r["arm_link_mass_kg"])
                                       for r in sorted(rows, key=lambda r: r["arm_link_mass_kg"]) if r["passes"]]
    # These two negotiable requirements classify options on the frontier; all other gates remain active.
    qualified = {(p["upper_wall_m"], p["forearm_wall_m"]): p for p in report["qualified_by_stress_displacement_margin"]}
    alternatives = []
    for row, summary in zip(rows, report["tradeoffs"]):
        failed = {finding["check"] for finding in summary["findings"]}
        if failed - {"link_mass_budget", "stress_headroom", "displacement_headroom"} or row.get("payload_tolerance", True) is None:
            continue
        key = (row["upper_wall_m"], row["forearm_wall_m"])
        point = qualified.get(key)
        if point is None:
            point = _margin_stock(row, target_kg, required_reserve_kg, stress_limit_pa, tool_limit_m)
        alternatives.append(dict(**point, within_mass_budget=None if link_mass_budget_kg is None
                                 else point["arm_link_mass_kg"] <= link_mass_budget_kg,
                                 meets_required_headroom=point["minimum_fractional_headroom"] >= min_stress_displacement_headroom))
    report["mass_common_headroom_frontier"] = _mass_frontier(alternatives, lambda p: -p["minimum_fractional_headroom"])
    if compare_frontier_torques:
        frontier_gauges = {(p["upper_wall_m"], p["forearm_wall_m"]) for p in report["mass_common_headroom_frontier"]}
        needed = frontier_gauges | set(qualified) if holding_rating_reserve is not None else frontier_gauges
        requirements = {(r["upper_wall_m"], r["forearm_wall_m"]): _stock_holding_requirements(
                r, target_kg, required_reserve_kg, report["torque_limits_nm"], holding_rating_reserve)
                for r in rows if (r["upper_wall_m"], r["forearm_wall_m"]) in needed}
        _frontier_holding_torques(report["mass_common_headroom_frontier"], requirements)
        if holding_rating_reserve is not None:
            report["holding_rating_reserve"] = holding_rating_reserve
            joints = {}
            for gauge in sorted(qualified):
                for joint, entry in requirements[gauge].items():
                    if joint not in joints or entry["required_nm"] > joints[joint]["required_nm"]:
                        joints[joint] = dict(**entry, nominal_upper_wall_m=gauge[0], nominal_forearm_wall_m=gauge[1])
            report["common_holding_ratings_all_eligible"] = dict(stock_count=len(qualified), joints=joints)
            if holding_rating_candidates:
                report["holding_rating_catalog"] = _screen_holding_catalog(
                    holding_rating_candidates, joints, report["torque_limits_nm"])
                if shared_rating_joints is not None:
                    report["shared_holding_rating"] = _shared_holding_rating(shared_rating_joints, report["holding_rating_catalog"])
    report["mass_common_headroom_upgrades"] = _frontier_upgrades(report["mass_common_headroom_frontier"])
    if best is None:
        misses = []
        margin_misses = []
        for row, summary in zip(rows, report["tradeoffs"]):
            failed_checks = {finding["check"] for finding in summary["findings"]}
            if selection_objective == "max-symmetric-payload" and row["payload_tolerance"] is None:
                continue
            if min_stress_displacement_headroom and failed_checks and failed_checks <= {"stress_headroom", "displacement_headroom"}:
                margin_misses.append(_margin_stock(row, target_kg, required_reserve_kg, stress_limit_pa, tool_limit_m))
            if failed_checks != {"displacement"}:
                continue
            point = displacement_point(row, target_kg, required_reserve_kg)
            misses.append(dict(upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"],
                               arm_link_mass_kg=row["arm_link_mass_kg"], limit_m=tool_limit_m,
                               demand_m=point["worst_displacement_m"], witness=point["witness"],
                               required_reduction_m=point["worst_displacement_m"] - tool_limit_m))
        if min_stress_displacement_headroom:
            nearest = min(margin_misses, key=_margin_rank, default=None)
            if nearest is not None:
                nearest.update(required_fractional_headroom=min_stress_displacement_headroom,
                               shortfall_fraction=min_stress_displacement_headroom-nearest["minimum_fractional_headroom"])
            report["closest_common_headroom_only_miss"] = nearest
        report["closest_displacement_only_miss"] = min(misses, default=None, key=lambda m: (
            m["required_reduction_m"], m["arm_link_mass_kg"], m["upper_wall_m"], m["forearm_wall_m"]))
    return report


def select_for_export(options, pose, include_pose, *, configurations=None):
    """Screen the full catalog, then replay checked export poses for the selected geometry."""
    waypoints = options.get("waypoints")
    if waypoints is not None and (not isinstance(waypoints, dict) or not waypoints):
        raise ValueError("Provide at least one named waypoint")
    waypoints = default_waypoints() if waypoints is None else dict(waypoints)

    def waypoint(angles, label, include):
        existing = next((key for key, value in waypoints.items()
                        if isinstance(value, (list, tuple)) and list(angles) == list(value)), None)
        if existing is not None or not include:
            return existing
        if label in waypoints:
            raise ValueError(f"Waypoint name {label!r} already identifies a different pose")
        waypoints[label] = list(angles)
        return label

    matched = waypoint(pose, "export_pose", include_pose or configurations is not None)
    sample_names = []
    if configurations is not None:
        if not 2 <= len(configurations) <= 17 or list(configurations[-1]) != list(pose):
            raise ValueError("Static samples must end at the export pose and contain 2 to 17 configurations")
        sample_names = [waypoint(angles, f"clearance_sample_{i}", True) for i, angles in enumerate(configurations)]
    report = select_walls(**(options | {"waypoints": waypoints}))
    selected = report["selected"]
    if matched is None:
        qualification = dict(status="geometry_only")
    elif selected is None:
        qualification = dict(status="no_qualifying_design", waypoint=matched)
    else:
        def replay_pose(name):
            replay = select_walls(**(options | dict(upper_walls_m=[selected["upper_wall_m"]],
                                forearm_walls_m=[selected["forearm_wall_m"]], waypoints={name: waypoints[name]},
                                include_joint_requirements=True)))
            row, = replay.pop("candidates")
            if not row["passes"]:
                raise ValueError("Pose-specific qualification disagrees with catalog selection")
            result = dict(status="qualified_static", waypoint=name,
                        scope={k: v for k, v in replay.items() if k not in ("tradeoffs", "selected", "qualified_by_mass", "mass_displacement_frontier", "selection_result")},
                        endpoints=row.get("endpoints", {"nominal": row}))
            if "reserve_case" in row:
                reserve = row["reserve_case"]
                result["reserve_endpoints"] = reserve.get("endpoints", {"nominal": reserve})
            return result

        qualification = replay_pose(matched)
        if sample_names:
            samples = []
            governing_torques = {}
            capacity = dict(min_payload_kg=0., max_payload_kg=None, lower_witness=None, upper_witness=None,
                            target_kg=report["target_kg"])
            combined = dict(capacity, feasible=True)
            with_stress = combined.copy()
            for i, name in enumerate(sample_names):
                replay = qualification if name == matched else replay_pose(name)
                endpoints = {key: dict(peak_root_stress_pa=row["peak_root_stress_pa"],
                                       stress_link=row["stress_link"], peak_tool_displacement_m=row["peak_tool_displacement_m"],
                                       passes=row["passes"]) for key, row in replay["endpoints"].items()}
                for endpoint, row in replay["endpoints"].items():
                    bounds = row["torque_payload_bounds"]
                    witness = dict(sample_index=i, waypoint=name, joints_rad=waypoints[name], endpoint=endpoint,
                                   upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"])
                    for span, result in ((bounds, capacity), (row["combined_payload_bounds"], combined),
                                         (row["stress_combined_payload_bounds"], with_stress)):
                        if not span.get("feasible", True):
                            result.update(feasible=False, reason=span["reason"], infeasible_witness=witness)
                            continue
                        if span["min_payload_kg"] > result["min_payload_kg"]:
                            constraint = span.get("min_constraint", "torque")
                            joint = bounds["min_limiting_joint"] if constraint == "torque" else None
                            result.update(min_payload_kg=span["min_payload_kg"],
                                          lower_witness=dict(**witness, constraint=constraint, joint=joint, **span.get("min_corner", {})))
                        hi = span["max_payload_kg"]
                        if hi is not None and (result["max_payload_kg"] is None or hi < result["max_payload_kg"]):
                            constraint = span.get("max_constraint", "torque")
                            joint = bounds["limiting_joint"] if constraint == "torque" else None
                            result.update(max_payload_kg=hi, upper_witness=dict(**witness, constraint=constraint, joint=joint, **span.get("max_corner", {})))
                    for load in row["joint_requirements"]:
                        joint = load["joint"]
                        prior = governing_torques.get(joint)
                        if prior is None or load["required_nm"] > prior["required_nm"]:
                            governing_torques[joint] = dict(
                                    gravity_magnitude_nm=load["required_nm"]/report["torque_margin"],
                                    required_nm=load["required_nm"],
                                    rating_nm=report["torque_limits_nm"][joint], spare_nm=load["spare_nm"],
                                    **witness)
                samples.append(dict(index=i, fraction=i/(len(sample_names)-1), waypoint=name,
                                    joints_rad=waypoints[name], endpoints=endpoints))
            for result in (capacity, combined, with_stress):
                if result["max_payload_kg"] is not None and result["min_payload_kg"] > result["max_payload_kg"]:
                    result.update(feasible=False, reason="Sample and geometry intervals do not overlap")
                if not result.get("feasible", True):
                    result.update(min_payload_kg=None, max_payload_kg=None)
                hi = result["max_payload_kg"]
                result["additional_above_target_kg"] = None if hi is None else hi - result["target_kg"]
            qualification["sampled_segment"] = dict(status="qualified_static", samples=samples,
                                                     torque_only_payload_interval=capacity,
                                                     torque_and_displacement_payload_interval=combined,
                                                     torque_displacement_and_root_stress_payload_interval=with_stress,
                                                     torque_unit="N m", torque_margin=report["torque_margin"],
                                                     governing_joint_torques=governing_torques)
    if sample_names:
        report["static_segment_waypoints"] = sample_names
    report["export_pose_qualification"] = qualification
    return report


def add_static_arguments(parser):
    """Share the static load and catalog options between the selector and scenario comparison."""
    parser.add_argument("--upper-walls-m", nargs="+", type=float, required=True)
    parser.add_argument("--forearm-walls-m", nargs="+", type=float, required=True)
    parser.add_argument("--stress-limit-pa", type=float, required=True)
    parser.add_argument("--tool-limit-m", type=float, required=True)
    parser.add_argument("--paired-bending-depth", type=int, default=0,
                        help="Refine inconclusive continuous bending change bounds up to 0–10 bisections per path")
    parser.add_argument("--paired-increase-limits", nargs=2, type=float, metavar=("STRESS_PA","BENDING_M"),
                        help="Cap same-corner root stress magnitude increase and same-pose tool bending increase versus starting stock")
    parser.add_argument("--elastic-play-span", dest="elastic_play_spans", nargs=2, action="append",
                        metavar=("JOINT","FULL_SPAN_RAD"), help="Modeled output backlash for the shared tool-origin budget")
    parser.add_argument("--service-payload-range-kg", type=float, nargs=2, metavar=("MIN","MAX"),
                        help="Require the complete closed payload range to satisfy the shared elastic/play capacity checks")
    parser.add_argument("--elastic-play-capacity", action="store_true",
                        help="Intersect torque, root normal stress, elastic displacement and elastic-plus-play bounds over payload mass")
    parser.add_argument("--elastic-play-limit-m", type=float, help="Combined elastic displacement and backlash allowance")
    parser.add_argument("--beam-axial-limit-m", type=float, help="Separate tool displacement limit from axial strain plus bending of both tubes")
    parser.add_argument("--capacity-plate", action="store_true", help="Apply local wall plate compression and elastic applicability throughout the payload interval")
    parser.add_argument("--capacity-column", action="store_true", help="Apply the specified global column model across the axial displacement payload interval")
    parser.add_argument("--capacity-von-mises", action="store_true", help="Apply the same-corner von Mises allowable across the axial displacement payload interval")
    parser.add_argument("--capacity-torsional-shear", action="store_true", help="Apply the torsional shear allowable across the full axial displacement payload interval")
    parser.add_argument("--capacity-root-stress", action="store_true", help="Apply root normal stress limits over the entire torque and axial-displacement payload interval")
    parser.add_argument("--beam-axial-capacity", action="store_true", help="Intersect static torque and axial-plus-bending payload intervals over actual wall endpoints")
    parser.add_argument("--shared-rating-joints", nargs="+", metavar="JOINT",
                        help="Select the lowest common catalog output rating for the listed axes")
    parser.add_argument("--holding-rating-candidate", dest="holding_rating_candidates", action="append",
                        nargs=2, metavar=("JOINT","OUTPUT_NM"), help="Candidate static joint output rating, repeat per value")
    parser.add_argument("--holding-rating-reserve", type=float,
                        help="Fraction of joint output rating to keep unused after the static torque margin; reports frontier sizing")
    parser.add_argument("--compare-frontier-torques", action="store_true",
                        help="Compare joint peak holding requirements across mass/headroom frontier stock")
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True)
    parser.add_argument("--link-mass-budget-kg", type=float, help="Inclusive total nominal mass limit for the six moving links in kg")
    parser.add_argument("--min-stress-displacement-headroom", type=float, default=0.,
                        help="Minimum remaining fraction of each stress and displacement limit at configured point loads")
    parser.add_argument("--selection-objective", choices=("min-mass", "min-worst-displacement", "max-symmetric-payload"), default="min-mass",
                        help="Choose among designs meeting all enabled checks and the nominal link mass budget")
    parser.add_argument("--required-reserve-kg", type=float, default=0.,
                        help="Require all configured static checks at both target and target plus this reserve in kg")
    parser.add_argument("--target-kg", type=float, default=SPEC.payload_kg)
    parser.add_argument("--tool-mass-kg", type=float, default=0.)
    parser.add_argument("--tool-com-m", nargs=3, type=float, default=(0., 0., 0.))
    parser.add_argument("--wall-undersize-m", nargs=2, type=float, default=(0., 0.),
                        metavar=("UPPER", "FOREARM"), help="Maximum thickness loss at fixed outer dimensions")
    parser.add_argument("--joint-stiffness-nm-rad", type=float, nargs=6,
                        help="Positive output stiffnesses for J1 through J6 in N m/rad")
    parser.add_argument("--column-compressive-yield-pa", type=float, help="Optional compressive yield for the column model in Pa")
    parser.add_argument("--plate-buckling-k", type=float, help="Dimensionless local plate buckling coefficient")
    parser.add_argument("--plate-min-factor", type=float, default=1., help="Required ratio of elastic plate critical stress to applied compression (at least one)")
    parser.add_argument("--plate-proportional-limit-pa", type=float, help="Material compressive proportional limit for plate screening")
    parser.add_argument("--buckling-model", choices=("euler", "johnson-euler"), default="euler",
                        help="Explicitly select Johnson below the Euler transition for an isotropic ductile link")
    parser.add_argument("--buckling-k-factors", type=float, nargs=2, metavar=("UPPER", "FOREARM"),
                        help="Effective-length factors for weak-axis global Euler buckling")
    parser.add_argument("--buckling-min-factor", type=float, help="Minimum modeled column capacity to applied load ratio")
    parser.add_argument("--principal-tension-limit-pa", type=float, help="Allowable tensile principal stress")
    parser.add_argument("--root-tension-limit-pa", type=float, help="Additional axial-plus-bending root tensile limit in Pa")
    parser.add_argument("--root-compression-limit-pa", type=float, help="Additional axial-plus-bending root compression magnitude in Pa")
    parser.add_argument("--principal-compression-limit-pa", type=float, help="Allowable compressive principal stress magnitude")
    parser.add_argument("--von-mises-limit-pa", type=float,
                        help="Allowable equivalent stress from co-located root normal stress and torsional shear")
    parser.add_argument("--torsional-shear-limit-pa", type=float,
                        help="Allowable absolute torsional wall shear stress in either tube, in pascals")
    parser.add_argument("--tube-torsion", action="store_true",
                        help="Include thin-wall closed-section torsion under eccentric gravity loads")
    parser.add_argument("--tool-rotation-limit-rad", type=float,
                        help="Maximum static small-angle tool orientation error in radians")
    parser.add_argument("--pointing-axis", type=float, nargs=3, metavar=("X", "Y", "Z"),
                        help="Tool-local pointing direction, normalized internally")
    parser.add_argument("--pointing-limit-rad", type=float, help="Angular pointing tolerance about that direction")
    stand = parser.add_mutually_exclusive_group()
    stand.add_argument("--standoff-range-m", nargs=2, type=float, metavar=("NEAR", "FAR"),
                      help="Evaluate the entire closed standoff range in metres")
    stand.add_argument("--standoff-m", type=float, help="Nominal distance to plane normal to pointing axis")
    parser.add_argument("--target-offset-limit-m", type=float, help="Allowable lateral error at that plane")
    parser.add_argument("--waypoints", help="JSON file mapping pose names to six joint angles in radians")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_static_arguments(parser)
    parser.add_argument("--payload-com-m", nargs=3, type=float, default=(0.,0.,0.),
                        metavar=("X","Y","Z"), help="Payload center in metres relative to the rigid tool frame")
    parser.add_argument("--export-selected", metavar="NEW_DIR",
                        help="Write nominal upper/forearm STEP solids and arm URDF for the qualifying selection")
    parser.add_argument("--export-pose-rad", metavar="ANGLE", nargs=6, type=float,
                        help="Also export posed assembly STEP at J1 through J6 angles in radians")
    parser.add_argument("--qualify-export-pose", action="store_true",
                        help="Include the export pose in static catalog selection and save its endpoint checks")
    parser.add_argument("--min-stock-clearance-m", type=float,
                        help="Require each non-adjacent pair to be separated and meet this nominal posed gap")
    parser.add_argument("--clearance-from-rad", type=float, nargs=6, metavar="ANGLE",
                        help="Start angles of the linear joint segment ending at the export pose")
    parser.add_argument("--clearance-samples", type=int, help="2 to 17 clearance samples including both endpoints")
    parser.add_argument("--qualify-clearance-samples", action="store_true",
                        help="Add every CAD clearance configuration to static wall selection")
    args = parser.parse_args()
    try:
        if args.waypoints:
            args.waypoints = load_waypoints(args.waypoints)
        export_directory = vars(args).pop("export_selected")
        pose = vars(args).pop("export_pose_rad")
        start = vars(args).pop("clearance_from_rad")
        count = vars(args).pop("clearance_samples")
        if (start is not None or count is not None) and (start is None or pose is None or count is None or not 2 <= count <= 17):
            parser.error("Sampled clearance requires --clearance-from-rad, --export-pose-rad and 2 to 17 --clearance-samples")
        qualify_segment = vars(args).pop("qualify_clearance_samples")
        if qualify_segment and start is None:
            parser.error("--qualify-clearance-samples requires a sampled clearance segment")
        configurations = joint_segment_samples(start, pose, count) if qualify_segment else None
        qualify = vars(args).pop("qualify_export_pose")
        clearance = vars(args).pop("min_stock_clearance_m")
        if clearance is not None and (pose is None or not math.isfinite(clearance) or clearance < 0):
            parser.error("--min-stock-clearance-m requires --export-pose-rad and a finite nonnegative value")
        if qualify and pose is None:
            parser.error("--qualify-export-pose requires --export-pose-rad")
        if pose is not None and not export_directory:
            parser.error("--export-pose-rad requires --export-selected")
        report = select_walls(**vars(args)) if pose is None else select_for_export(vars(args), pose, qualify, configurations=configurations)
        if export_directory:
            from .wall_export import export_selected
            if report["selected"] is None:
                print(json.dumps(report, indent=2, allow_nan=False))
                budget = report.get("link_mass_budget", {})
                deficit = budget.get("minimum_shortfall_kg")
                if deficit is not None and deficit > 0:
                    parser.exit(2, f"Lightest load-qualified design exceeds link mass budget by {deficit:.9g} kg. No bundle written.\n")
                parser.exit(2, "No qualifying design across the selection poses; no bundle written.\n")
            from .stock_clearance import StockClearanceRejected
            try:
                bundle = export_selected(report["selected"], export_directory, pose_rad=pose,
                                         qualification=report.get("export_pose_qualification"),
                                         min_stock_clearance_m=clearance, clearance_from_rad=start, clearance_samples=count)
            except StockClearanceRejected as exc:
                report["export_clearance_acceptance"] = exc.assessment
                print(json.dumps(report, indent=2, allow_nan=False))
                parser.exit(2, f"{exc}\n")
            if clearance is not None:
                key = "stock_clearance" if start is None else "sampled_stock_clearance"
                report["export_clearance_acceptance"] = bundle["posed_assembly"][key]["acceptance"]
            report["export_directory"] = export_directory
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError, ModuleNotFoundError) as exc:
        parser.error(str(exc))
