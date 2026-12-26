"""Compare gripper subdivision levels under a declared local detail budget."""
import argparse
import io
from pathlib import Path
import json

import trimesh

from scripts import app_gripper_aperture as aperture
from scripts import audit_app_gripper_candidate as candidate
from scripts import audit_app_gripper_pose_return as pose
from scripts import choose_app_gripper_opening as opening
from scripts import export_app_gripper_refinement as export
from scripts.glb_resource_inventory import inventory

LEVELS = (0, 1, 2, 3)
MIN_TRIANGLES = 1000


def variant(level):
    if type(level) is not int or level not in LEVELS:
        raise ValueError("Unregistered subdivision level")
    reference = aperture.fixture()
    import hashlib
    decision = json.loads(export.CHOICE.read_text())
    if hashlib.sha256(export.CHOICE.read_bytes()).hexdigest() != export.CHOICE_SHA:
        raise ValueError("Changed opening decision")
    if aperture.digest(reference) != decision["source_sha256"]:
        raise ValueError("Changed gripper source")
    initial = opening.opened(reference, decision["selected_per_jaw_mm"])
    scene = trimesh.load_scene(io.BytesIO(initial), file_type="glb", process=False)
    for key, mesh in list(scene.geometry.items()):
        for _ in range(level):
            mesh = mesh.subdivide()
        scene.geometry[key] = mesh
    return scene.export(file_type="glb")


def audit():
    reference, manifest = export.candidate()
    expected_pose = pose.measurements(reference)
    rows = []
    for level in LEVELS:
        blob = variant(level)
        if level == 3 and aperture.digest(blob) != manifest["glb_sha256"]:
            raise ValueError("Refined control identity mismatch")
        result = candidate.audit(blob)
        actual_pose = pose.measurements(blob)
        pose_error = max(abs(actual_pose[k][field]-expected_pose[k][field])
                         for k in expected_pose for field in ("minimum_gap_mm", "minimum_overlap_mm"))
        triangles = inventory(blob)["declared_node_triangles"]
        topology_ok = (not result["missing_nodes"] and not result["added_nodes"]
                       and not result["changed_invariants"])
        functional_ok = (all(v == "within_screen" for v in result["functional"].values())
                         and result["insertion_margin_pass"] and pose_error <= .001
                         and all(r["passes"] for r in actual_pose.values()))
        rows.append(dict(level=level, sha256=aperture.digest(blob), bytes=len(blob), triangles=triangles,
                         topology_preserved=topology_ok, functional_pass=functional_ok,
                         maximum_pose_metric_error_mm=pose_error,
                         eligible=topology_ok and functional_ok and triangles >= MIN_TRIANGLES))
    eligible = [r for r in rows if r["eligible"]]
    choice = min(eligible, key=lambda r: (r["triangles"], r["level"]))["level"] if eligible else None
    return dict(schema="daedalus.app_gripper_detail_choice.v1", reference_sha256=manifest["glb_sha256"],
                minimum_triangles=MIN_TRIANGLES, options=rows, selected_level=choice,
                scope="Synthetic midpoint subdivision with a declared illustrative detail floor. "
                      "Local file sizes and sampled geometry only. No APP runtime, credits or GPU measurement.")


def export_selected(directory):
    decision = audit()
    level = decision["selected_level"]
    if level is None:
        raise ValueError("No eligible detail level")
    row, = [r for r in decision["options"] if r["level"] == level]
    blob = variant(level)
    if aperture.digest(blob) != row["sha256"]:
        raise ValueError("Selected output changed")
    directory = Path(directory)
    glb, receipt = directory / "gripper-detail.glb", directory / "source-manifest.json"
    if glb.exists() or receipt.exists():
        raise FileExistsError("Candidate or manifest already exists")
    directory.mkdir(parents=True, exist_ok=True)
    with glb.open("xb") as f:
        f.write(blob)
    record = dict(reference_sha256=decision["reference_sha256"], selected=row,
                  service_result=None, credit_quote=None)
    with receipt.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(export_selected(args.output_dir) if args.output_dir else audit(), indent=2, allow_nan=False))
