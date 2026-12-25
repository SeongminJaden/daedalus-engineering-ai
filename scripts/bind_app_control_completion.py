"""Validate manual APP completion evidence before unlocking offline control plans."""
import argparse
import json
import math
from pathlib import Path

from scripts.bind_beta_evidence_receipt import bind
from scripts.validate_app_spatial_rows import registered_stress_limits, texture_rows_consistent


def contradicted(measurement):
    """Reject explicit local screen failures despite a manual pass declaration."""
    if measurement.get("passes_section_screen") is False:
        return True
    if measurement.get("status") in {"unresolved", "review_incomplete", "review_count",
                                     "review_correspondence", "outside_screen"}:
        return True
    sections = measurement.get("sections")
    if sections is not None:
        if not isinstance(sections, list) or not sections:
            return True
        return any(not isinstance(row, dict) or contradicted(row) for row in sections)
    return False


def stress_contradicted(measurement):
    """Require complete sampled geometry and no out-of-tolerance texture pixels."""
    texture = measurement.get("texture", measurement)
    geometry = measurement.get("geometry")
    if not isinstance(texture, dict) or contradicted(texture):
        return True
    pixels = texture.get("pixels_above_tolerance")
    if type(pixels) is not int or pixels != 0:
        return True
    # The texture-only comparator has no geometry screen.
    if measurement.get("schema") == "daedalus.app_texture_minification_return.v1":
        return texture.get("status") != "measured"
    if not isinstance(geometry, dict):
        return True
    probes = geometry.get("probes")
    comparison = geometry.get("source_comparison")
    if not isinstance(comparison, dict):
        return True
    screen = measurement.get("geometry_screen")
    if not isinstance(screen, dict) or screen.get("status") != "within_screen":
        return True
    error, limit = comparison.get("max_abs_mm"), screen.get("tolerance_mm")
    if (type(error) not in (int, float) or type(limit) not in (int, float)
            or not math.isfinite(error) or not math.isfinite(limit)
            or not 0 <= error <= limit or screen.get("max_abs_mm") != error):
        return True
    paired = comparison.get("paired")
    return (type(probes) is not int or probes <= 0 or paired != probes
            or geometry.get("sha256") != measurement.get("supplied_sha256")
            or comparison.get("source_sha256") != measurement.get("source_sha256")
            or geometry.get("missing") != 0 or geometry.get("ambiguous") != 0)


def registration_contradicted(registration):
    if not isinstance(registration, dict) or registration.get("status") != "measured":
        return True
    requested = registration.get("requested_probes")
    height = registration.get("max_height_delta_mm")
    limit = registration.get("height_tolerance_mm")
    return (type(requested) is not int or requested <= 0
            or registration.get("paired_probes") != requested
            or registration.get("probes_above_rgb_tolerance") != 0
            or type(height) not in (int, float) or type(limit) not in (int, float)
            or not math.isfinite(height) or not math.isfinite(limit)
            or not 0 <= height <= limit)


def topology_contradicted(screen):
    """Validate the reported manifold counts and recompute invariant changes."""
    if (not isinstance(screen, dict) or screen.get("schema") != "daedalus.app_surface_topology.v1"
            or screen.get("status") != "within_screen" or screen.get("changed_invariants") != []):
        return True
    keys = ("connected_components", "boundary_components", "nonmanifold_edges", "euler")
    records = [screen.get(name) for name in ("source_topology", "supplied_topology")]
    for row in records:
        if not isinstance(row, dict):
            return True
        counts = ("vertices", "faces", "edges", "connected_components", "boundary_edges",
                  "boundary_components", "nonmanifold_edges", "euler")
        if any(type(row.get(key)) is not int for key in counts):
            return True
        v, f, e = (row[key] for key in ("vertices", "faces", "edges"))
        boundary = row["boundary_edges"]
        if (min(v, f, e, row["connected_components"]) <= 0
                or not 0 <= boundary <= e or not 0 <= row["boundary_components"] <= boundary
                or (boundary == 0) != (row["boundary_components"] == 0)
                or row["nonmanifold_edges"] != 0 or row["connected_components"] > v
                or row["euler"] != v - e + f or 3*f != 2*e - boundary):
            return True
    return any(records[0][key] != records[1][key] for key in keys)


def boundary_contradicted(screen):
    """Require a complete, internally consistent boundary distance screen."""
    if (not isinstance(screen, dict) or screen.get("schema") != "daedalus.app_boundary_registration.v1"
            or screen.get("status") != "within_screen" or screen.get("tolerance_mm") != 0.1):
        return True
    counts = [screen.get(key) for key in ("source_edges", "supplied_edges")]
    distances = [screen.get(key) for key in ("source_to_supplied_mm", "supplied_to_source_mm", "max_distance_mm")]
    return (any(type(n) is not int or not 0 < n <= 8192 for n in counts)
            or any(type(d) not in (int, float) or not math.isfinite(d) or not 0 <= d <= 0.1 for d in distances)
            or distances[2] != max(distances[:2]))


def completion(record):
    if (record.get("manual_receipt_verified") is not True
            or record.get("billing_final_verified") is not True
            or record.get("control_pass_verified") is not True
            or not isinstance(record.get("verification_reference"), str)
            or not record["verification_reference"].strip()):
        raise ValueError("Manual receipt, control pass and final billing verification required")
    packet, receipt = record["packet"], record["receipt"]
    measurement = packet.get("measurement", {})
    if (not isinstance(measurement, dict)
            or measurement.get("source_sha256") != record.get("input_sha256")
            or measurement.get("supplied_sha256") != packet.get("supplied_sha256")):
        raise ValueError("APP measurement source or output mismatch")
    if contradicted(measurement):
        raise ValueError("APP measurement failed the local screen")
    stress_schema = measurement.get("schema") in {
        "daedalus.app_stress_control.v1", "daedalus.app_texture_minification_return.v1"}
    if (str(packet.get("case_id", "")).startswith("stress-") or stress_schema):
        if stress_contradicted(measurement):
            raise ValueError("APP stress measurement failed or lacks local screen evidence")
    registration = packet.get("texture_registration")
    if str(packet.get("case_id", "")).startswith("stress-") and registration is None:
        raise ValueError("APP stress completion requires source-bound texture registration")
    if registration is not None and registration_contradicted(registration):
        raise ValueError("APP texture registration failed the local screen")
    if registration is not None and not texture_rows_consistent(registration):
        raise ValueError("APP texture registration rows disagree with the summary")
    topology = packet.get("surface_topology")
    if topology is not None and topology_contradicted(topology):
        raise ValueError("APP surface topology failed the local screen")
    boundary = packet.get("boundary_registration")
    if (str(packet.get("case_id", "")).startswith("stress-") or boundary is not None) and boundary_contradicted(boundary):
        raise ValueError("APP boundary registration failed the local screen")
    result = bind(packet, receipt, record["input_sha256"], "app")
    if result["status"] != "fields_match":
        raise ValueError("APP evidence binding requires review")
    return result["input_sha256"]


def planned_completion(record):
    """Bind a completed control to its exact planned case and measured screen."""
    from scripts.plan_app_input_controls import CASES, read_pinned

    case_files = {key: name for key, name, _ in CASES}
    schemas = {
        "smoke": "conveyor_sections", "roller": "conveyor_sections",
        "thin-wall": "louver_sections", "access": "bin_aisles",
        "routing": "cable_sections", "inspection": "inspection_contrast",
        "color": "color_target", "stress-base": "stress_control",
        "stress-mesh": "stress_control", "stress-texture": "texture_minification_return",
        "stress-combined": "stress_control",
    }
    packet = record.get("packet", {})
    case = {"louver": "thin-wall", "bin": "access", "cable": "routing"}.get(
        packet.get("case_id"), packet.get("case_id"))
    if case not in case_files:
        raise ValueError("Unknown planned APP case")
    limits = {row["file"]: row for row in read_pinned("app-input-limits-v1.json")["cases"]}
    source = limits[case_files[case]]
    if source["status"] != "verified" or record.get("input_sha256") != source["sha256"]:
        raise ValueError("Planned APP source mismatch")
    measurement = packet.get("measurement", {})
    if measurement.get("schema") != "daedalus.app_" + schemas[case] + ".v1":
        raise ValueError("Planned APP measurement schema mismatch")
    if case in {"smoke", "roller"}:
        sections = measurement.get("sections")
        passed = (measurement.get("passes_section_screen") is True and isinstance(sections, list)
                  and bool(sections) and all(isinstance(s, dict) and s.get("passes_section_screen") is True
                                             for s in sections))
    elif case in {"thin-wall", "access", "routing"}:
        sections = measurement.get("sections")
        passed = (isinstance(sections, list) and bool(sections)
                  and all(isinstance(s, dict) and s.get("status") == "within_screen" for s in sections))
    elif case.startswith("stress-") and not registered_stress_limits(packet):
        raise ValueError("Planned APP quality limits differ from registered limits")
    elif case in {"inspection", "color"}:
        passed = measurement.get("status") == "within_screen"
    else:
        topology = packet.get("surface_topology")
        passed = (not stress_contradicted(measurement) and packet.get("texture_registration") is not None
                  and not topology_contradicted(topology) and not boundary_contradicted(packet.get("boundary_registration")))
    if not passed:
        raise ValueError("Planned APP measurement lacks a passing local screen")
    return completion(record)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, help="Private local completion evidence")
    args = p.parse_args()
    print(completion(json.loads(args.record.read_text())))
