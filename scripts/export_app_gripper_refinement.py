"""Prepare a refined synthetic gripper for manual APP testing, without running APP."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import app_gripper_aperture as aperture
from scripts import choose_app_gripper_opening as opening
from scripts import screen_app_gripper_workpiece as workpiece
from scripts.audit_app_gripper_function import compare as functional

CHOICE = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-gripper-opening-choice-v1.json"
CHOICE_SHA = "b0a05b887d1e4ad91cd1e742b1bba294879b5132c1e906686ac7c39b2158a0bd"
SUBDIVISIONS = 3


def candidate():
    raw = CHOICE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CHOICE_SHA:
        raise ValueError("Changed opening decision")
    decision = json.loads(raw)
    source = aperture.fixture()
    if aperture.digest(source) != decision["source_sha256"]:
        raise ValueError("Changed gripper source")
    amount = decision["selected_per_jaw_mm"]
    initial = opening.opened(source, amount)
    if aperture.digest(initial) != decision["cases"][str(amount)]["sha256"]:
        raise ValueError("Changed selected opening")
    scene = trimesh.load_scene(io.BytesIO(initial), file_type="glb", process=False)
    before = sum(len(m.faces) for m in scene.geometry.values())
    for key, mesh in list(scene.geometry.items()):
        for _ in range(SUBDIVISIONS):
            mesh = mesh.subdivide()
        scene.geometry[key] = mesh
    blob = scene.export(file_type="glb")
    refined = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    after = sum(len(m.faces) for m in refined.geometry.values())
    if after != before * 4 ** SUBDIVISIONS or not np.allclose(scene.bounds, refined.bounds, atol=1e-7):
        raise ValueError("Refinement changed the expected geometry")
    checks = functional(blob, initial)["screens"]
    section = workpiece.screen(blob)
    if any(v != "within_screen" for v in checks.values()) or not section["all_sampled_clearance_pass"]:
        raise ValueError("Refined gripper failed local functional screens")
    return blob, dict(schema="daedalus.app_gripper_refinement.v1", source_sha256=aperture.digest(source),
        opening_sha256=aperture.digest(initial), decision_sha256=CHOICE_SHA,
        glb_sha256=aperture.digest(blob), bytes=len(blob), subdivisions=SUBDIVISIONS,
        source_triangles=before, refined_triangles=after, functional_screens=checks,
        minimum_sampled_clearance_mm=min(r["worst_width_clearance_mm"] for r in section["sections"]),
        provenance="Synthetic rigid gripper with midpoint subdivision",
        app_result=None, cloud_session=None, credit_debit=None)


def export(directory):
    blob, manifest = candidate()
    directory = Path(directory)
    glb, receipt = directory / "gripper-refined.glb", directory / "source-manifest.json"
    if glb.exists() or receipt.exists():
        raise FileExistsError("Candidate or manifest already exists")
    directory.mkdir(parents=True, exist_ok=True)
    with glb.open("xb") as f:
        f.write(blob)
    with receipt.open("x") as f:
        json.dump(manifest, f, indent=2, allow_nan=False)
        f.write("\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.output_dir), indent=2))
