"""Run a bounded B-rep kinematic path screen for the frozen keyed assembly.

This evaluates static CAD overlap at sampled poses. It does not model contact
dynamics, a robot controller, AeroPyle output, or physical insertion.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import platform
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import build123d as b


ROOT = Path(__file__).resolve().parents[1]
TASK_CARD = ROOT / "docs/physical_ai/task_cards/keyed_shaft_insertion_task_001.json"
CASE_RECORD = ROOT / "docs/physical_ai/geometry_pilot_004.json"
VOLUME_CUTOFF_MM3 = 1e-6


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stepped_values(start: float, target: float, step: float) -> list[float]:
    """Return inclusive, evenly spaced scalar waypoints in either direction."""
    if step <= 0:
        raise ValueError("step must be positive")
    span = target - start
    count = round(abs(span) / step)
    if not math.isclose(count * step, abs(span), rel_tol=0, abs_tol=1e-9):
        raise ValueError("step must divide the path length exactly")
    direction = 1 if span >= 0 else -1
    values = [round(start + direction * i * step, 9)
              for i in range(count + 1)]
    if not math.isclose(values[-1], target, rel_tol=0, abs_tol=1e-9):
        raise ValueError("path did not include the requested target")
    return values


def _overlap_volume_mm3(left, right) -> float:
    overlap = left & right
    return 0.0 if overlap is None else max(0.0, float(overlap.volume))


def _load_shapes(task_card_path: Path, case_record_path: Path):
    """Import STEP solids while the extraction directory is still alive."""
    task = json.loads(task_card_path.read_text())
    case = json.loads(case_record_path.read_text())
    package_path = (task_card_path.parent / task["source_package"]).resolve()
    package_data = package_path.read_bytes()
    package_sha = _sha256(package_data)
    if package_sha != task["source_package_sha256"]:
        raise ValueError("Task card package hash mismatch")
    if package_sha != case["source_package_sha256"]:
        raise ValueError("Case record package hash mismatch")
    if task["case_id"] != case["case_id"]:
        raise ValueError("Task card and case record IDs differ")

    with zipfile.ZipFile(package_path) as archive:
        protocol_data = archive.read("protocol.json")
        if _sha256(protocol_data) != case["protocol_sha256"]:
            raise ValueError("Frozen protocol hash mismatch")
        protocol = json.loads(protocol_data)
        if protocol["case_id"] != case["case_id"]:
            raise ValueError("Frozen protocol case ID mismatch")
        source_parts: dict[str, bytes] = {}
        for part in ("shaft", "hub", "key"):
            step_data = archive.read(f"sources/{part}.step")
            if _sha256(step_data) != case["source_cad"][part]["step_sha256"]:
                raise ValueError(f"Frozen {part} STEP hash mismatch")
            source_parts[part] = step_data

    temp = tempfile.TemporaryDirectory(prefix="daedalus-keyed-path-")
    try:
        paths = {}
        for part, data in source_parts.items():
            path = Path(temp.name) / f"{part}.step"
            path.write_bytes(data)
            paths[part] = path
        shapes = {part: b.import_step(path) for part, path in paths.items()}
    except Exception:
        temp.cleanup()
        raise
    return task, case, protocol, package_sha, shapes, temp


def evaluate(task_card_path: Path = TASK_CARD,
             case_record_path: Path = CASE_RECORD) -> dict:
    task, case, protocol, package_sha, shapes, temp = _load_shapes(
        task_card_path, case_record_path)
    started = time.monotonic()
    try:
        path_protocol = task["geometric_path_protocol"]
        shaft_path = path_protocol["shaft_translation_x_mm"]
        key_path = path_protocol["key_x_offset_mm"]
        shaft_x = stepped_values(shaft_path["start"], shaft_path["target"],
                                 shaft_path["step"])
        key_x = stepped_values(key_path["start"], key_path["target"],
                               key_path["step"])
        offsets = path_protocol["shaft_lateral_offset_controls_z_um"]
        query_bound = len(offsets) * len(shaft_x) + 2 * len(key_x)
        if query_bound > path_protocol["max_brep_boolean_queries"]:
            raise ValueError("Planned B-rep query count exceeds the frozen limit")

        hub, shaft, key = shapes["hub"], shapes["shaft"], shapes["key"]
        tracks = []
        queries = 0
        for offset_um in offsets:
            offset_mm = offset_um / 1000
            samples = []
            for x_mm in shaft_x:
                pose = b.Pos(x_mm, 0, offset_mm) * shaft
                overlap = _overlap_volume_mm3(hub, pose)
                queries += 1
                if time.monotonic() - started > path_protocol["max_run_seconds"]:
                    raise TimeoutError("B-rep path pilot exceeded its time limit")
                samples.append({
                    "shaft_translation_x_mm": x_mm,
                    "shaft_hub_overlap_volume_mm3": overlap,
                })

            source_label = next(
                row for row in protocol["labels"]
                if row["rotation_deg_about_x"] == 0
                and row["offset_z_um"] == offset_um)
            expected = path_protocol[
                "expected_terminal_labels_by_absolute_offset_um"][
                    str(abs(offset_um))]
            terminal_volume = samples[-1]["shaft_hub_overlap_volume_mm3"]
            maximum_volume = max(
                item["shaft_hub_overlap_volume_mm3"] for item in samples)
            if source_label["label"] != expected:
                raise ValueError(f"Task card expectation disagrees at {offset_um} µm")
            if expected in ("clear", "boundary") and maximum_volume > VOLUME_CUTOFF_MM3:
                raise ValueError(f"Unexpected shaft interference along {offset_um} µm path")
            if expected == "interference" and terminal_volume <= VOLUME_CUTOFF_MM3:
                raise ValueError(f"Interference control not detected at {offset_um} µm")
            first_collision = next((
                item["shaft_translation_x_mm"] for item in samples
                if item["shaft_hub_overlap_volume_mm3"] > VOLUME_CUTOFF_MM3), None)
            tracks.append({
                "offset_z_um": offset_um,
                "expected_terminal_label": expected,
                "analytic_terminal_clearance_um":
                    source_label["analytic_minimum_clearance_um"],
                "first_collision_x_mm": first_collision,
                "maximum_overlap_volume_mm3": maximum_volume,
                "terminal_overlap_volume_mm3": terminal_volume,
                "status": "PASS",
                "samples": samples,
            })

        key_samples = []
        for x_offset_mm in key_x:
            key_pose = b.Pos(x_offset_mm, 0, 0) * key
            hub_overlap = _overlap_volume_mm3(hub, key_pose)
            shaft_at_goal = b.Pos(0, 0, 0) * shaft
            shaft_overlap = _overlap_volume_mm3(shaft_at_goal, key_pose)
            queries += 2
            if time.monotonic() - started > path_protocol["max_run_seconds"]:
                raise TimeoutError("B-rep key path exceeded its time limit")
            if max(hub_overlap, shaft_overlap) > VOLUME_CUTOFF_MM3:
                raise ValueError(f"Unexpected key interference at X offset {x_offset_mm} mm")
            key_samples.append({
                "key_x_offset_mm": x_offset_mm,
                "hub_overlap_volume_mm3": hub_overlap,
                "shaft_overlap_volume_mm3": shaft_overlap,
            })

        if queries > path_protocol["max_brep_boolean_queries"]:
            raise ValueError("Observed B-rep query count exceeded the frozen limit")
        elapsed = time.monotonic() - started
        return {
            "schema_version": 1,
            "run_id": "keyed_shaft_insertion_brep_sweep_20261208_001",
            "task_id": task["task_id"],
            "case_id": case["case_id"],
            "status": "PASS",
            "evidence_level": "CAD_BREP_KINEMATIC_SWEEP_SCREEN_ONLY",
            "task_card_sha256": _sha256(task_card_path.read_bytes()),
            "case_record_sha256": _sha256(case_record_path.read_bytes()),
            "source_package_sha256": package_sha,
            "source_step_sha256": {
                part: metadata["step_sha256"]
                for part, metadata in case["source_cad"].items()
            },
            "environment": {
                "os": platform.platform(),
                "python": platform.python_version(),
                "build123d": importlib.metadata.version("build123d"),
            },
            "units": "B-rep and swept translations are in millimetres; offsets are recorded in micrometres.",
            "boolean_volume_cutoff_mm3": VOLUME_CUTOFF_MM3,
            "query_count": queries,
            "elapsed_seconds": elapsed,
            "shaft_insertion_tracks": tracks,
            "key_seating_path": {
                "status": "PASS",
                "samples": key_samples,
            },
            "limitations": [
                "Only static B-rep intersections at the listed waypoints were checked.",
                "No contact dynamics, forces, friction, compliance, controller or policy was evaluated.",
                "No AeroPyle optimization or physical insertion was performed.",
            ],
            "simulation": False,
            "physical_validation": False,
            "aeropyle_tested": False,
        }
    finally:
        temp.cleanup()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-card", type=Path, default=TASK_CARD)
    parser.add_argument("--case-record", type=Path, default=CASE_RECORD)
    parser.add_argument("--output", type=Path,
                        help="write a new JSON report; refuses to overwrite")
    args = parser.parse_args()
    report = evaluate(args.task_card, args.case_record)
    payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x") as stream:
            stream.write(payload)
        print(f"Wrote {args.output}")
    else:
        sys.stdout.write(payload)


if __name__ == "__main__":
    main()
