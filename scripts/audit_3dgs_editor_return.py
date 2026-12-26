"""Check a supplied 3DGS PLY against the registered guard-deletion control."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from scripts import prepare_web_3dgs_fixture as fixture

SOURCE_SHA = "47e62d445cd3d66ff561e4da4836fbd7a1d3fa915198b37324b138c737d8c199"
TYPES = {"float": "<f4", "float32": "<f4", "double": "<f8", "float64": "<f8",
         "uchar": "u1", "uint8": "u1", "int": "<i4", "int32": "<i4"}
POSITION_TOL_M = 1e-6
ATTRIBUTE_TOL = 1e-5


def parse_ply(blob):
    if len(blob) > 64 * 1024 * 1024:
        raise ValueError("PLY exceeds local size limit")
    header, marker, body = blob.partition(b"end_header\n")
    if not marker:
        header, marker, body = blob.partition(b"end_header\r\n")
    if not marker or len(header) > 65536:
        raise ValueError("Missing or unsupported PLY header")
    lines = header.decode("ascii").splitlines()
    if lines[:1] != ["ply"] or len(lines) < 3:
        raise ValueError("Invalid PLY header")
    formats = {"format binary_little_endian 1.0", "format ascii 1.0"}
    if lines[1] not in formats:
        raise ValueError("Unsupported PLY format")
    count, fields = None, []
    for line in lines[2:]:
        parts = line.split()
        if not parts or parts[0] in ("comment", "obj_info"):
            continue
        if parts[:2] == ["element", "vertex"] and len(parts) == 3 and count is None:
            count = int(parts[2])
        elif parts[0] == "property" and len(parts) == 3 and parts[1] in TYPES and count is not None:
            fields.append((parts[2], TYPES[parts[1]]))
        else:
            raise ValueError("Only scalar vertex PLY is supported")
    if (count is None or not 0 <= count <= 100_000 or not 1 <= len(fields) <= 128
            or len(dict(fields)) != len(fields)):
        raise ValueError("Invalid vertex count or fields")
    if lines[1] == "format binary_little_endian 1.0":
        dtype = np.dtype(fields)
        if len(body) != count * dtype.itemsize:
            raise ValueError("PLY payload length mismatch")
        data = np.frombuffer(body, dtype=dtype, count=count)
        result = {name: data[name].astype(float) for name, _ in fields}
    else:
        tokens = body.split()
        if len(tokens) != count * len(fields):
            raise ValueError("PLY payload length mismatch")
        values = np.asarray(tokens, dtype=float).reshape(count, len(fields))
        result = {name: values[:, i] for i, (name, _) in enumerate(fields)}
    if not {"x", "y", "z"} <= result.keys() or any(not np.isfinite(v).all() for v in result.values()):
        raise ValueError("Invalid PLY positions or attributes")
    return result


def audit(blob):
    raw = fixture.encode()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Changed fixture")
    source, supplied = parse_ply(raw), parse_ply(blob)
    xyz = lambda fields: np.column_stack([fields[k] for k in ("x", "y", "z")])
    ref, got = xyz(source), xyz(supplied)
    groups = [group for group, _, _ in fixture.points()]
    distances, indices = cKDTree(ref).query(got, k=1)
    matched = distances <= POSITION_TOL_M
    used = set(int(i) for i in indices[matched])
    duplicate = int(matched.sum()) - len(used)
    missing = {g: sum(i not in used for i, label in enumerate(groups) if label == g)
               for g in sorted(set(groups))}
    required = set(source) - {"x", "y", "z"}
    absent = sorted(required - supplied.keys())
    changed = {}
    for name in sorted(required & supplied.keys()):
        delta = np.abs(source[name][indices[matched]] - supplied[name][matched])
        n = int((delta > ATTRIBUTE_TOL).sum())
        if n:
            changed[name] = n
    expected = (len(got) == 280 and missing == {"guard": 98, "plate": 0, "rail": 0}
                and not duplicate and bool(matched.all()) and not absent and not changed)
    return dict(schema="daedalus.3dgs_editor_return.v1", source_sha256=SOURCE_SHA,
                supplied_sha256=hashlib.sha256(blob).hexdigest(), supplied_count=len(got),
                matched_count=int(matched.sum()), unmatched_count=int((~matched).sum()),
                duplicate_matches=duplicate, missing_by_group=missing, missing_attributes=absent,
                changed_attribute_counts=changed, expected_guard_deletion_matches=expected,
                position_tolerance_m=POSITION_TOL_M, attribute_tolerance=ATTRIBUTE_TOL,
                scope="Local scalar PLY correspondence only. No editor execution, visual quality "
                      "or service provenance is established.")


def deletion_control(group):
    raw = fixture.encode()
    header, body = raw.split(b"end_header\n", 1)
    width = len(fixture.PROPERTIES) * 4
    rows = [body[i:i+width] for i in range(0, len(body), width)]
    keep = [row for row, (label, _, _) in zip(rows, fixture.points(), strict=True) if label != group]
    return header.replace(b"element vertex 378", f"element vertex {len(keep)}".encode()) + b"end_header\n" + b"".join(keep)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    if args.control == bool(args.candidate):
        parser.error("Provide a returned PLY or --control")
    result = (dict(schema="daedalus.3dgs_editor_controls.v1", synthetic=True,
                   identity=audit(fixture.encode()), expected=audit(deletion_control("guard")),
                   wrong_region=audit(deletion_control("rail"))) if args.control else audit(args.candidate.read_bytes()))
    print(json.dumps(result, indent=2, allow_nan=False))
