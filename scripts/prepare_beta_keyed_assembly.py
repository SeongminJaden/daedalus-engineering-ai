"""Prepare one synthetic keyed-shaft assembly and verify CAD fit labels.

The fixed CAD family parameters and mating dimensions make this a bounded,
reproducible CPU preparation run. Boolean fit checks are geometric CAD
calculations; they are not contact simulation or physical insertion tests.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import sys
from pathlib import Path

import build123d as b
import trimesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from geometry.cad_export.hollow_rect import import_step
from geometry.cad_export.kernel import require_kernel
from geometry.cad_export.mesh_fallback import export_stl
from scripts.prepare_beta_asset import prepare, sha256


SHAFT = {"radius_m": 0.010, "length_m": 0.060,
         "flat_depth_m": 0.003, "flat_width_m": 0.016}
HUB = {"outer_radius_mm": 15.0, "bore_radius_mm": 10.1,
       "length_mm": 30.0, "slot_width_mm": 14.2,
       "slot_bottom_y_mm": 6.95, "slot_top_y_mm": 11.0}
KEY = {"length_mm": 30.0, "width_mm": 14.0,
       "bottom_y_mm": 7.0, "top_y_mm": 10.0}
OFFSETS_UM = (-125, -100, -75, -50, 0, 50, 75, 100, 125)
ORIENTATIONS_DEG = (0, 90, 180, 270)
MM3_TO_M3 = 1e-9
BOOLEAN_VOLUME_TOLERANCE_MM3 = 1e-6
TESSELLATION_LINEAR_TOLERANCE_MM = 0.001
TESSELLATION_ANGULAR_TOLERANCE_RAD = 0.05


def _canonical_sha(value: dict) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def _keyed_shaft_family():
    """Load the existing family definition without optional dataset schemas."""
    name = "_daedalus_physical_ai_families"
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "core/part_dataset/families.py")
    if spec is None or spec.loader is None:
        raise ImportError("Cannot load the keyed_shaft family definition")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module.KEYED_SHAFT


def analytic_clearance_um(offset_z_um: float) -> float:
    """Minimum source design margin at an aligned orientation and Z offset."""
    radius_mm = SHAFT["radius_m"] * 1000
    depth_mm = SHAFT["flat_depth_m"] * 1000
    actual_flat_width_mm = 2 * math.sqrt(2 * radius_mm * depth_mm - depth_mm ** 2)
    offset_mm = abs(offset_z_um) / 1000
    margins_mm = (
        HUB["bore_radius_mm"] - radius_mm - offset_mm,
        (HUB["slot_width_mm"] - KEY["width_mm"]) / 2 - offset_mm,
        (actual_flat_width_mm - KEY["width_mm"]) / 2,
        KEY["bottom_y_mm"] - HUB["slot_bottom_y_mm"],
        HUB["slot_top_y_mm"] - KEY["top_y_mm"],
    )
    return min(margins_mm) * 1000


def _overlap_volume_mm3(left, right) -> float:
    overlap = left & right
    return 0.0 if overlap is None else float(overlap.volume)


def _export_component(shape, name: str, source_id: str, output: Path,
                      kernel) -> dict:
    part_dir = output / "parts" / name
    part_dir.mkdir(parents=True, exist_ok=False)
    step_path = part_dir / "source.step"
    stl_path = part_dir / "source.stl"
    kernel.module.export_step(shape, str(step_path))
    step_roundtrip = import_step(step_path, kernel)
    if not math.isclose(float(step_roundtrip.volume), float(shape.volume),
                        rel_tol=1e-9, abs_tol=1e-6):
        raise ValueError(f"{name} STEP round-trip changed its B-rep volume")
    export_stl(shape, stl_path, kernel,
               tolerance=TESSELLATION_LINEAR_TOLERANCE_MM,
               angular_tolerance=TESSELLATION_ANGULAR_TOLERANCE_RAD)
    bundle_dir = part_dir / "bundle"
    asset_manifest = prepare(stl_path, bundle_dir, unit="mm", up_axis="y",
                              licence="Apache-2.0", source_id=source_id)
    mesh = trimesh.load_scene(bundle_dir / "visual.glb", process=False).to_mesh()
    return {
        "source_id": source_id,
        "step_sha256": sha256(step_path),
        "stl_sha256": sha256(stl_path),
        "glb_sha256": asset_manifest["glb_sha256"],
        "glb_bytes": asset_manifest["glb_bytes"],
        "triangles": asset_manifest["triangles"],
        "volume_m3_step": float(shape.volume) * MM3_TO_M3,
        "volume_m3_glb": float(mesh.volume),
        "glb_watertight": bool(mesh.is_watertight),
        "unit": "m",
        "up_axis": "Y",
    }


def _fit_labels(hub, shaft, key, kernel) -> list[dict]:
    labels = []
    for angle in ORIENTATIONS_DEG:
        rotation = b.Rotation(angle, 0, 0)
        rotated_shaft = rotation * shaft
        rotated_key = rotation * key
        for offset_um in OFFSETS_UM:
            offset = offset_um / 1000
            shaft_pose = b.Pos(0, 0, offset) * rotated_shaft
            key_pose = b.Pos(0, 0, offset) * rotated_key
            shaft_overlap = _overlap_volume_mm3(hub, shaft_pose)
            key_overlap = _overlap_volume_mm3(hub, key_pose)
            collision = (shaft_overlap + key_overlap) > BOOLEAN_VOLUME_TOLERANCE_MM3
            clearance = analytic_clearance_um(offset_um) if angle == 0 else None
            if angle == 0 and clearance is not None and clearance > 1e-9:
                expected = "clear"
            elif angle == 0 and clearance is not None and abs(clearance) <= 1e-9:
                expected = "boundary"
            elif angle == 0 and clearance is not None:
                expected = "interference"
            else:
                expected = None
            observed = "interference" if collision else (
                "clear" if angle == 0 and clearance is not None and clearance > 1e-9
                else "boundary")
            if expected is not None and observed != expected:
                raise ValueError(
                    f"CAD Boolean outcome {observed} disagrees with analytic "
                    f"label {expected} at rotation {angle} deg, offset {offset_um} um")
            if angle != 0 and offset_um == 0 and not collision:
                raise ValueError(f"Key orientation {angle} deg unexpectedly fits the hub")
            labels.append({
                "rotation_deg_about_x": angle,
                "offset_z_um": offset_um,
                "analytic_minimum_clearance_um": clearance,
                "shaft_overlap_volume_mm3": shaft_overlap,
                "key_overlap_volume_mm3": key_overlap,
                "label": observed,
                "measurement": "exact B-rep Boolean intersection with volume cutoff "
                               f"{BOOLEAN_VOLUME_TOLERANCE_MM3:g} mm^3",
            })
    return labels


def prepare_case(output: Path) -> dict:
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    try:
        kernel = require_kernel()
        design = {"shaft": SHAFT, "hub": HUB, "key": KEY,
                  "offsets_um": OFFSETS_UM, "orientations_deg": ORIENTATIONS_DEG}
        design_sha = _canonical_sha(design)
        case_id = f"keyed_shaft_assembly_{design_sha[:12]}"

        family = _keyed_shaft_family()
        if not family.admissible(SHAFT):
            raise ValueError("Frozen keyed-shaft dimensions violate family constraints")
        shaft_dir = output / "parts" / "shaft"
        shaft_dir.mkdir(parents=True, exist_ok=False)
        shaft_cad_step = shaft_dir / "source.step"
        shaft_design = family.build(SHAFT, kernel)
        kernel.module.export_step(shaft_design, str(shaft_cad_step))
        shaft = import_step(shaft_dir / "source.step", kernel)
        shaft_expected_volume_m3 = family.volume_m3(SHAFT)
        shaft_step_volume_m3 = float(shaft.volume) * MM3_TO_M3
        if not math.isclose(shaft_step_volume_m3, shaft_expected_volume_m3,
                            rel_tol=1e-6, abs_tol=1e-15):
            raise ValueError("Keyed-shaft STEP volume differs from family closed form")
        stl_path = shaft_dir / "source.stl"
        export_stl(shaft, stl_path, kernel,
                   tolerance=TESSELLATION_LINEAR_TOLERANCE_MM,
                   angular_tolerance=TESSELLATION_ANGULAR_TOLERANCE_RAD)
        source_id = f"keyed_shaft_{design_sha[:12]}"
        shaft_bundle = shaft_dir / "bundle"
        shaft_asset = prepare(stl_path, shaft_bundle, unit="mm", up_axis="y",
                              licence="Apache-2.0", source_id=source_id)
        shaft_mesh = trimesh.load_scene(shaft_bundle / "visual.glb", process=False).to_mesh()
        shaft_info = {
            "source_id": source_id,
            "family": "keyed_shaft",
            "parameters": SHAFT,
            "expected_volume_m3": shaft_expected_volume_m3,
            "step_sha256": sha256(shaft_dir / "source.step"),
            "stl_sha256": sha256(stl_path),
            "glb_sha256": shaft_asset["glb_sha256"],
            "glb_bytes": shaft_asset["glb_bytes"],
            "triangles": shaft_asset["triangles"],
            "volume_m3_step": shaft_step_volume_m3,
            "volume_m3_glb": float(shaft_mesh.volume),
            "glb_watertight": bool(shaft_mesh.is_watertight),
            "unit": "m", "up_axis": "Y",
        }

        hub_len = HUB["length_mm"]
        outer = b.Rotation(0, 90, 0) * (
            b.Pos(0, 0, hub_len / 2) * b.Cylinder(HUB["outer_radius_mm"], hub_len))
        bore = b.Rotation(0, 90, 0) * (
            b.Pos(0, 0, hub_len / 2) * b.Cylinder(HUB["bore_radius_mm"], hub_len * 1.1))
        slot_height = HUB["slot_top_y_mm"] - HUB["slot_bottom_y_mm"]
        slot = b.Pos(hub_len / 2,
                     (HUB["slot_top_y_mm"] + HUB["slot_bottom_y_mm"]) / 2, 0) * \
            b.Box(hub_len * 1.1, slot_height, HUB["slot_width_mm"])
        hub = outer - bore - slot
        key = b.Pos(KEY["length_mm"] / 2,
                    (KEY["top_y_mm"] + KEY["bottom_y_mm"]) / 2, 0) * \
            b.Box(KEY["length_mm"], KEY["top_y_mm"] - KEY["bottom_y_mm"], KEY["width_mm"])

        hub_id = f"keyed_hub_{design_sha[:12]}"
        key_id = f"shaft_key_{design_sha[:12]}"
        hub_info = _export_component(hub, "hub", hub_id, output, kernel)
        key_info = _export_component(key, "key", key_id, output, kernel)
        # Keep the exact native CAD solids for Boolean task labels. STEP
        # round-trip volume is checked separately; OCCT's imported-shape
        # Boolean can be indeterminate at the rotated-key contact boundary.
        labels = _fit_labels(hub, shaft, key, kernel)

        actual_flat_width_mm = 2 * math.sqrt(
            2 * SHAFT["radius_m"] * 1000 * SHAFT["flat_depth_m"] * 1000
            - (SHAFT["flat_depth_m"] * 1000) ** 2)
        protocol = {
            "schema_version": 1, "case_id": case_id,
            "task": "keyed shaft insertion into a slotted hub",
            "evidence_level": "synthetic CAD geometry; no dynamics or physical trial",
            "units": "m in GLB; mm in source design parameters",
            "frames": {"shaft_axis": "X", "keyseat_normal": "+Y",
                       "lateral_offset_axis": "Z"},
            "design": design,
            "derived": {"keyseat_chord_width_mm": actual_flat_width_mm,
                        "keyseat_depth_mm": SHAFT["flat_depth_m"] * 1000,
                        "aligned_clearance_um_at_zero_offset": analytic_clearance_um(0)},
            "frozen_conditions": {"rotations_deg_about_x": ORIENTATIONS_DEG,
                                  "offset_z_um": OFFSETS_UM,
                                  "clearance_policy": "clear only when minimum analytic margin is positive; zero is boundary"},
            "labels": labels,
            "collision_model": "OpenCascade B-rep Boolean volume; no contact dynamics",
            "boolean_volume_tolerance_mm3": BOOLEAN_VOLUME_TOLERANCE_MM3,
            "tessellation": {"linear_tolerance_mm": TESSELLATION_LINEAR_TOLERANCE_MM,
                             "angular_tolerance_rad": TESSELLATION_ANGULAR_TOLERANCE_RAD},
            "rights": "Apache-2.0; fully synthetic geometry",
            "aeropyle_tested": False, "physical_validation": False,
        }
        (output / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n")
        report = {
            "schema_version": 1, "case_id": case_id, "design_sha256": design_sha,
            "kernel": kernel.name,
            "kernel_version": importlib.metadata.version(kernel.name),
            "generator_sha256": sha256(Path(__file__)),
            "family_generator_sha256": sha256(ROOT / "core/part_dataset/families.py"),
            "tessellation": {"linear_tolerance_mm": TESSELLATION_LINEAR_TOLERANCE_MM,
                             "angular_tolerance_rad": TESSELLATION_ANGULAR_TOLERANCE_RAD},
            "parts": {"shaft": shaft_info, "hub": hub_info, "key": key_info},
            "protocol_sha256": sha256(output / "protocol.json"),
            "status": "CAD_TO_GLB_AND_BOOLEAN_LABELS_VERIFIED",
            "simulation": False, "physical_validation": False, "aeropyle_tested": False,
        }
        (output / "run_report.json").write_text(json.dumps(report, indent=2) + "\n")
        return report
    except Exception as exc:
        (output / "failure.json").write_text(json.dumps({
            "error_type": type(exc).__name__, "error": str(exc)}, indent=2) + "\n")
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare_case(args.output), indent=2))


if __name__ == "__main__":
    main()
