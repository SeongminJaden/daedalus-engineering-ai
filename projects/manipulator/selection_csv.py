"""Export selected startup profiles and their governing engineering checks."""
import csv
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


_COLUMNS = (
    "layout", "length_change_m", "status", "unmet_checks",
    "outer_height_m", "outer_width_m", "nominal_wall_m", "nominal_forearm_mass_kg",
    "startup_forearm_root_stress_pa", "stress_pose", "stress_wall_m",
    "startup_tcp_bending_m", "bending_pose", "bending_wall_m",
    "governing_joint", "required_joint_rating_nm", "joint_rating_headroom_nm",
    "attachment", "station_basis", "drawing_strategy", "applied_radius_a_m",
    "applied_radius_b_m", "station_clearance_headroom_m",
)


_DIMENSIONS = ("outer_height_m","outer_width_m","nominal_wall_m")
_CANDIDATE_COLUMNS = (*_COLUMNS,"candidate_status","stress_limit_pa","stress_headroom_pa",
                      "bending_limit_m","bending_headroom_m","joint_rating_nm","station_status","rejection_details")


def _selected_candidate(group):
    selected = group["selected"]
    if selected is None:
        return None
    candidate = next((item for item in group["candidates"] if item["passes"] is True and
                      all(item[k]==selected[k] for k in _DIMENSIONS)),None)
    if candidate is None:
        raise ValueError("Selected stock has no matching passing candidate in the comparison")
    return candidate


def _selection_rows(group):
    row = {key:group[key] for key in ("layout","length_change_m","status")}
    candidate = _selected_candidate(group)
    if candidate is None:
        unmet = {reason["check"] for candidate in group["candidates"] for reason in candidate["rejection_reasons"]}
        row["unmet_checks"] = ", ".join(sorted(unmet | set(group["missing_requirements"])))
        yield row
        return
    yield from _stock_rows(row,candidate,group["selected"].get("applied_pin_drawings",{}))


def _candidate_rows(group):
    selected = _selected_candidate(group)
    base = {key:group[key] for key in ("layout","length_change_m","status")}
    if not group["candidates"]:
        yield dict(base,candidate_status="no_candidates",unmet_checks=", ".join(sorted(group["missing_requirements"])))
    for candidate in group["candidates"]:
        status = ("selected" if candidate is selected else "eligible" if candidate["passes"] is True
                  else "rejected" if candidate["passes"] is False else "unassessed")
        reasons = candidate["rejection_reasons"]
        unmet = {r["check"] for r in reasons} | set(group["missing_requirements"])
        row = dict(base,candidate_status=status,unmet_checks=", ".join(sorted(unmet)),
                   rejection_details=json.dumps(reasons,ensure_ascii=False,separators=(",",":"),allow_nan=False))
        if "payload_cases" in candidate:
            ratings = candidate.get("required_startup_ratings_by_joint",{})
            row["startup_rating_sizing_status"] = ratings.get("status")
            row["startup_rating_sizing_json"] = json.dumps(ratings,separators=(",",":"),allow_nan=False)
            for axis,entry in ratings.get("joints",{}).items():
                row[axis+"_required_installed_rating_nm"] = entry["required_installed_rating_nm"]
                row[axis+"_upgrade_nm"] = entry["upgrade_nm"]
            for label,case in candidate["payload_cases"].items():
                row[f"{label}_payload_kg"] = case["payload_kg"]
                row[f"{label}_payload_passes"] = case["passes"]
                for metric,unit in (("stress","pa"),("bending","m"),("joint","nm")):
                    witness = case["governing_dimension_cases"][metric]
                    row[f"{label}_payload_{metric}_headroom_{unit}"] = witness.get("headroom_"+unit)
        if "stock_undersize_m" in group:
            case = candidate["undersize_case"]
            row.update(undersize_outer_height_m=case["outer_height_m"],undersize_outer_width_m=case["outer_width_m"],
                       undersize_passes=case["passes"],undersize_forearm_mass_kg=case.get("nominal_forearm_mass_kg"),
                       undersize_stress_headroom_pa=(case.get("governing_startup_forearm_root_stress") or {}).get("headroom_pa"),
                       undersize_bending_headroom_m=(case.get("governing_startup_tcp_bending") or {}).get("headroom_m"))
        if "governing_dimension_cases" in candidate:
            for metric,witness in candidate["governing_dimension_cases"].items():
                unit = {"stress":"headroom_pa","bending":"headroom_m","joint":"headroom_nm"}[metric]
                for key in ("case",unit,"outer_height_m","outer_width_m"):
                    row[f"dimension_{metric}_{key}"] = witness.get(key)
            joint = candidate["governing_dimension_cases"].get("joint",{})
            for key in ("joint","pose","stock","wall_m","rating_nm","required_rating_nm"):
                row[f"dimension_joint_{key}"] = joint.get(key)
            row["dimension_joint_unassessed_cases"] = ", ".join(joint.get("unassessed_cases",[]))
            gate = candidate.get("joint_headroom_requirement",{})
            row["minimum_joint_headroom_nm"] = gate.get("required_nm")
            row["extra_joint_headroom_remaining_nm"] = gate.get("remaining_nm")
        if "stock_envelope_m" in group:
            row.update(group["stock_envelope_m"])
            for axis in ("height","width"):
                key = f"outer_{axis}_headroom_m"
                row[key] = candidate["stock_envelope"][key]
                if "stock_fit_allowances_m" in group:
                    allowances = group["stock_fit_allowances_m"][axis]
                    row[f"{axis}_oversize_m"] = allowances["oversize_m"]
                    row[f"{axis}_clearance_reserve_m"] = allowances["clearance_reserve_m"]
                    for k in (f"worst_outer_{axis}_m",f"worst_{axis}_fit_headroom_m"):
                        row[k] = candidate["stock_envelope"][k]
        if "pareto_comparison" in group:
            result = candidate["pareto"]
            row.update(pareto_status=result["status"],pareto_unassessed_metrics=", ".join(result.get("invalid_or_missing",[])))
            for key,value in result.get("dominated_by",{}).items():
                row["dominated_by_"+key] = value
        drawings = group["selected"].get("applied_pin_drawings",{}) if candidate is selected else {}
        yield from _stock_rows(row,candidate,drawings)


def _stock_rows(row,candidate,drawings):
    row.update({key:candidate[key] for key in (*_DIMENSIONS,"nominal_forearm_mass_kg")})
    stress = candidate.get("governing_startup_forearm_root_stress") or {}
    bending = candidate.get("governing_startup_tcp_bending") or {}
    torque = candidate.get("governing_startup_joint") or {}
    row.update(startup_forearm_root_stress_pa=stress.get("peak_pa"),stress_pose=stress.get("pose"),
               stress_wall_m=stress.get("wall_m"),startup_tcp_bending_m=bending.get("peak_m"),
               bending_pose=bending.get("pose"),bending_wall_m=bending.get("wall_m"),
               governing_joint=torque.get("joint"),required_joint_rating_nm=torque.get("required_rating_nm"),
               joint_rating_headroom_nm=torque.get("headroom_nm"))
    geometry = candidate["geometry"]
    checks = dict(geometry.get("pin_station_qualification",{}).get("attachments",{}))
    if "candidate_status" in row:
        row.update(stress_limit_pa=stress.get("limit_pa"),stress_headroom_pa=stress.get("headroom_pa"),
                   bending_limit_m=bending.get("limit_m"),bending_headroom_m=bending.get("headroom_m"),
                   joint_rating_nm=torque.get("rating_nm"))
    if drawings.keys()-checks.keys():
        raise ValueError("Applied pin drawing has no matching qualification evidence")
    if not checks:
        cones = geometry.get("sampled_self_interference",{}).get("grasp_axis_cone_sizing",{})
        for name,cone in cones.items():
            if "pin_stations" in cone:
                station = cone["pin_stations"]
                station = station.get("clearance_reserve",station)
                use_short = "manufacturing_span" in station
                evidence = station["manufacturing_span"] if use_short else station
                checks[name] = dict(basis="diagnostic_manufacturing_span" if use_short else "diagnostic_fixed_span",
                                    clearance_headroom_m=evidence.get("clearance_headroom_m"),status=evidence.get("status"))
    if not checks:
        yield row
    for name,decision in sorted(checks.items()):
        drawing = drawings.get(name,{})
        if "candidate_status" in row:
            row["station_status"] = decision.get("status")
            if not drawing and decision.get("applied_radii_m") is not None:
                drawing = dict(strategy=decision.get("strategy"),radii_m=decision["applied_radii_m"])
        a,b = drawing.get("radii_m",(None,None))
        yield dict(row,attachment=name,station_basis=decision.get("basis"),drawing_strategy=drawing.get("strategy"),
                   applied_radius_a_m=a,applied_radius_b_m=b,station_clearance_headroom_m=decision.get("clearance_headroom_m"))


def write_layout_selection_csv(report,path):
    """Publish a complete comparison summary at a new path, without replacing files."""
    _write_csv(report,path,_COLUMNS,_selection_rows)


def write_layout_candidates_csv(report,path):
    """Write the governing checks for every catalog candidate and station."""
    columns = _CANDIDATE_COLUMNS
    if any("extra_payload_kg" in group for group in report["comparisons"]):
        axes = sorted({axis for group in report["comparisons"] for candidate in group["candidates"]
                       for sizing in [candidate.get("required_startup_ratings_by_joint",{})]
                       for axis in sizing.get("axes",sizing.get("joints",{}))})
        columns += ("startup_rating_sizing_status","startup_rating_sizing_json")
        columns += tuple(axis+"_"+field for axis in axes for field in ("required_installed_rating_nm","upgrade_nm"))
        for label in ("nominal","high"):
            columns += tuple(f"{label}_payload_{field}" for field in ("kg","passes","stress_headroom_pa","bending_headroom_m","joint_headroom_nm"))
    if any("stock_undersize_m" in group for group in report["comparisons"]):
        columns += ("undersize_outer_height_m","undersize_outer_width_m","undersize_passes","undersize_forearm_mass_kg",
                    "undersize_stress_headroom_pa","undersize_bending_headroom_m")
    if any(group.get("independent_undersize_corners") for group in report["comparisons"]):
        for metric,unit in (("stress","headroom_pa"),("bending","headroom_m"),("joint","headroom_nm")):
            columns += tuple(f"dimension_{metric}_{key}" for key in ("case",unit,"outer_height_m","outer_width_m"))
        columns += tuple(f"dimension_joint_{k}" for k in ("joint","pose","stock","wall_m","rating_nm","required_rating_nm","unassessed_cases"))
        columns += ("minimum_joint_headroom_nm","extra_joint_headroom_remaining_nm")
    if any("stock_envelope_m" in group for group in report["comparisons"]):
        columns += ("max_outer_height_m","max_outer_width_m","outer_height_headroom_m","outer_width_headroom_m")
    if any("stock_fit_allowances_m" in group for group in report["comparisons"]):
        for axis in ("height","width"):
            columns += (f"{axis}_oversize_m",f"{axis}_clearance_reserve_m",f"worst_outer_{axis}_m",f"worst_{axis}_fit_headroom_m")
    if any("pareto_comparison" in group for group in report["comparisons"]):
        columns += ("pareto_status","pareto_unassessed_metrics",*("dominated_by_"+key for key in _DIMENSIONS))
    _write_csv(report,path,columns,_candidate_rows)


def _write_csv(report,path,columns,rows):
    path = Path(path)
    with NamedTemporaryFile(mode="w",encoding="utf-8",newline="",dir=path.parent) as temporary:
        writer = csv.DictWriter(temporary,fieldnames=columns,lineterminator="\n",quoting=csv.QUOTE_NONNUMERIC)
        writer.writeheader()
        for group in report["comparisons"]:
            for row in rows(group):
                for key,value in row.items():
                    if isinstance(value,str) and (value.lstrip().startswith(("=","+","-","@","＝","＋","－","＠"))
                                                  or value.startswith(("\t","\r","\n"))):
                        row[key] = "'"+value
                writer.writerow(row)
        temporary.flush()
        os.link(temporary.name,path)
