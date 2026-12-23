"""Write one deterministic, synthetic 3DGS PLY fixture for AeroPyle WEB editor testing."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "artifacts/beta/web-3dgs-editor/inspection-cell-v1.ply"
PROPERTIES = ["x", "y", "z", "nx", "ny", "nz", "f_dc_0", "f_dc_1", "f_dc_2"]
PROPERTIES += [f"f_rest_{i}" for i in range(45)]
PROPERTIES += ["opacity", "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]


def _color_dc(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    return tuple((c - 0.5) / 0.28209479177387814 for c in rgb)


def points() -> list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]:
    rows = []
    # A 20 x 12 gray plate, with a thin yellow perimeter rail.
    for ix in range(20):
        x = -0.19 + 0.02 * ix
        for iy in range(12):
            y = -0.11 + 0.02 * iy
            rows.append(("plate", (x, y, 0.0), (0.48, 0.52, 0.56)))
    for i in range(20):
        x = -0.19 + 0.02 * i
        for y in (-0.13, 0.13):
            rows.append(("rail", (x, y, 0.006), (0.92, 0.62, 0.08)))
    # Cyan U-guard: two posts and a semicircular crown around a 60 mm test volume.
    for side in (-1, 1):
        for j in range(16):
            z = 0.012 + j * 0.006
            rows.append(("guard", (side * 0.055, 0.0, z), (0.08, 0.78, 0.86)))
    for i in range(33):
        theta = math.pi * i / 32
        x = 0.055 * math.cos(theta)
        z = 0.102 + 0.055 * math.sin(theta)
        for y in (-0.012, 0.012):
            rows.append(("guard", (x, y, z), (0.08, 0.78, 0.86)))
    if len(rows) != 378:
        raise AssertionError(f"fixture point count drifted: {len(rows)}")
    return rows


def encode() -> bytes:
    rows = points()
    header = ["ply", "format binary_little_endian 1.0", f"element vertex {len(rows)}"]
    header.extend(f"property float {name}" for name in PROPERTIES)
    header.extend(["end_header", ""])
    payload = bytearray("\n".join(header).encode("ascii"))
    for _, xyz, rgb in rows:
        values = [*xyz, 0.0, 0.0, 1.0, *_color_dc(rgb)]
        values.extend([0.0] * 45)
        values.extend([2.197224577, math.log(0.003), math.log(0.003), math.log(0.003), 1.0, 0.0, 0.0, 0.0])
        if len(values) != len(PROPERTIES):
            raise AssertionError("PLY property/value count mismatch")
        payload.extend(struct.pack("<" + "f" * len(values), *values))
    return bytes(payload)


def manifest(data: bytes) -> dict:
    rows = points()
    groups = {}
    for name, xyz, rgb in rows:
        groups.setdefault(name, []).append((xyz, rgb))
    return {
        "schema": "ruelle.synthetic_3dgs_fixture.v1",
        "name": "inspection-cell-v1",
        "provenance": "procedurally authored deterministic synthetic fixture; no external assets",
        "format": "binary_little_endian PLY, degree-3 SH fields, isotropic 3 mm Gaussian scales",
        "splat_count": len(rows),
        "groups": {name: len(items) for name, items in groups.items()},
        "bounds_m": {axis: [min(p[1][i] for p in rows), max(p[1][i] for p in rows)] for i, axis in enumerate("xyz")},
        "distinct_rgb": sorted({tuple(round(c, 6) for c in rgb) for _, _, rgb in rows}),
        "file_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "intended_test": "single WEB 3DGS Editor open/edit/save workflow; select and delete the cyan U-guard once, then inspect splat count, extent, remaining rail and plate",
        "scope": "synthetic input and predeclared geometric checks only; no AeroPyle result until actually tested",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    data = encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    record = manifest(data)
    manifest_path = args.manifest or args.output.with_suffix(".json")
    manifest_path.write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
