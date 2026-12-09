"""Replay the 22 published grid-control records for AeroPyle job 346."""
import hashlib
import io
import json
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import trimesh

from evaluate_beta_helical_sleeve import evaluate


DATA = Path(__file__).resolve().parents[1] / "docs" / "physical_ai"


def main():
    record = json.loads((DATA / "helical-sleeve-web-346.json").read_text())
    with zipfile.ZipFile(DATA / "helical-sleeve-comparison-001.zip") as archive:
        source = archive.read("ascending.glb")
    if hashlib.sha256(source).hexdigest() != record["source"]["sha256"]:
        raise ValueError("The source GLB differs from the published input")
    mesh = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False).to_mesh()
    grid = record["coordinate_grid_control"]
    base = np.asarray(grid["origin_um"]) / 1e6
    cases = record["grid_refinement_fixed_origin_63"] + record["grid_origin_sweep_63"]
    with tempfile.TemporaryDirectory() as directory:
        candidate = Path(directory) / "control.glb"
        for case in cases:
            step = grid["step_um"] / 1e6 / case["divisor"]
            shift = case.get("origin_shift_fraction_xyz", [0, 0, 0])
            origin = base + np.asarray(shift) * step
            vertices = origin + step * np.rint((mesh.vertices - origin) / step)
            rounded = trimesh.Trimesh(vertices, mesh.faces, process=False)
            candidate.write_bytes(rounded.export(file_type="glb"))
            measured = evaluate(candidate, first_stations=63)
            if measured != case["measurement"]:
                raise ValueError(f"Replay mismatch at divisor {case['divisor']}, shift {shift}: {measured}")
    print(f"Verified {len(cases)} records, including GLB digests and sampled gaps.")


if __name__ == "__main__":
    main()
