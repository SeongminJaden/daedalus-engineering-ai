"""Export selected startup profiles and their governing engineering checks."""
import csv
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


def _selection_rows(group):
    row = {key:group[key] for key in ("layout","length_change_m","status")}
    selected = group["selected"]
    if selected is None:
        unmet = {reason["check"] for candidate in group["candidates"] for reason in candidate["rejection_reasons"]}
        row["unmet_checks"] = ", ".join(sorted(unmet | set(group["missing_requirements"])))
        yield row
        return
    dimensions = ("outer_height_m","outer_width_m","nominal_wall_m")
    candidate = next((item for item in group["candidates"] if item["passes"] is True and
                      all(item[k]==selected[k] for k in dimensions)),None)
    if candidate is None:
        raise ValueError("Selected stock has no matching passing candidate in the comparison")
    row.update({key:candidate[key] for key in (*dimensions,"nominal_forearm_mass_kg")})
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
    if selected.get("applied_pin_drawings",{}).keys()-checks.keys():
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
                                    clearance_headroom_m=evidence.get("clearance_headroom_m"))
    if not checks:
        yield row
    for name,decision in sorted(checks.items()):
        drawing = selected.get("applied_pin_drawings",{}).get(name,{})
        a,b = drawing.get("radii_m",(None,None))
        yield dict(row,attachment=name,station_basis=decision.get("basis"),drawing_strategy=drawing.get("strategy"),
                   applied_radius_a_m=a,applied_radius_b_m=b,station_clearance_headroom_m=decision.get("clearance_headroom_m"))


def write_layout_selection_csv(report,path):
    """Publish a complete comparison summary at a new path, without replacing files."""
    path = Path(path)
    with NamedTemporaryFile(mode="w",encoding="utf-8",newline="",dir=path.parent) as temporary:
        writer = csv.DictWriter(temporary,fieldnames=_COLUMNS,lineterminator="\n",quoting=csv.QUOTE_NONNUMERIC)
        writer.writeheader()
        for group in report["comparisons"]:
            for row in _selection_rows(group):
                for key,value in row.items():
                    if isinstance(value,str) and (value.lstrip().startswith(("=","+","-","@","＝","＋","－","＠"))
                                                  or value.startswith(("\t","\r","\n"))):
                        row[key] = "'"+value
                writer.writerow(row)
        temporary.flush()
        os.link(temporary.name,path)
