"""Compare source-relative bushing vertex colors on named static GLB nodes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_camera_pair import source_bytes
from scripts.prepare_animated_slide import parse
from scripts.prepare_web_textured_bank import accessor

POSITION_TOL_M = 1e-6
COLOR_TOL = 1 / 255 + 1e-8


def colors(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    doc, data = parse(blob)
    if doc.get("extensionsUsed"):
        raise ValueError("Extended GLB layouts are not supported")
    # This reader compares world coordinates only for flat, untransformed scenes.
    if any(any(k in node for k in ("matrix", "translation", "rotation", "scale", "children"))
           for node in doc["nodes"]):
        raise ValueError("Only flat world-coordinate scenes are supported")
    result = {}
    for node in doc["nodes"]:
        name = node.get("name", "")
        if not name.startswith("bushing-"):
            continue
        if name in result or any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
            raise ValueError("Expected unique, world-coordinate bushing leaves")
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        attr = primitive["attributes"]
        pos = accessor(doc, data, attr["POSITION"], 5126, "VEC3", 3, "<f4").astype(float)
        if not len(pos) or not np.isfinite(pos).all():
            raise ValueError("Invalid positions")
        rgb = None
        if "COLOR_0" in attr:
            a = doc["accessors"][attr["COLOR_0"]]
            width = {"VEC3": 3, "VEC4": 4}.get(a["type"])
            component = a["componentType"]
            types = {5121: ("u1", 255), 5123: ("<u2", 65535), 5126: ("<f4", 1)}
            if width is None or component not in types or (component != 5126 and not a.get("normalized")):
                raise ValueError("Unsupported color accessor")
            dtype, divisor = types[component]
            rgb = accessor(doc, data, attr["COLOR_0"], component, a["type"], width, dtype).astype(float) / divisor
            if len(rgb) != len(pos) or not np.isfinite(rgb).all() or np.any((rgb < 0) | (rgb > 1)):
                raise ValueError("Invalid vertex colors")
            if width == 3:
                rgb = np.column_stack((rgb, np.ones(len(rgb))))
        result[name] = (pos, rgb)
    return result


def unique_samples(pos, rgba):
    points, inverse = np.unique(pos, axis=0, return_inverse=True)
    if rgba is None:
        return points, None, None
    lo = np.full((len(points), 4), np.inf)
    hi = np.full((len(points), 4), -np.inf)
    np.minimum.at(lo, inverse, rgba)
    np.maximum.at(hi, inverse, rgba)
    return points, (lo + hi) / 2, np.any(hi - lo > COLOR_TOL, axis=1)


def compare_node(reference, supplied):
    a, ac, aa = unique_samples(*reference)
    b, bc, ba = unique_samples(*supplied)
    distance, index = cKDTree(b).query(a)
    reverse, _ = cKDTree(a).query(b)
    aligned = distance <= POSITION_TOL_M
    row = dict(source_points=len(a), candidate_points=len(b), unmatched_source=int((~aligned).sum()),
               unmatched_candidate=int((reverse > POSITION_TOL_M).sum()), color_available=ac is not None and bc is not None)
    if ac is None or bc is None:
        return dict(row, compared_points=0, changed_points=None, ambiguous_points=None, max_color_delta=None)
    ambiguous = aa | ba[index]
    valid = aligned & ~ambiguous
    delta = np.max(np.abs(ac - bc[index]), axis=1)
    return dict(row, compared_points=int(valid.sum()), changed_points=int((valid & (delta > COLOR_TOL)).sum()),
                ambiguous_points=int((aligned & ambiguous).sum()),
                max_color_delta=float(delta[valid].max()) if valid.any() else None)


def compare_sets(reference, supplied):
    common = sorted(reference.keys() & supplied.keys())
    rows = {name: compare_node(reference[name], supplied[name]) for name in common}
    return dict(missing_nodes=sorted(reference.keys()-supplied.keys()),
                added_nodes=sorted(supplied.keys()-reference.keys()), nodes=rows,
                changed_points=sum(r["changed_points"] or 0 for r in rows.values()),
                unassessed_nodes=[n for n,r in rows.items() if not r["color_available"] or
                                  r["unmatched_source"] or r["unmatched_candidate"] or r["ambiguous_points"]])


def compare(name, blob):
    source = source_bytes(name)
    ref = colors(source)
    if len(ref) != 36:
        raise ValueError("Unexpected source bushing roster")
    return dict(schema="daedalus.complex_bushing_colors.v1", source_sha256=PINS[name],
                candidate_sha256=hashlib.sha256(blob).hexdigest(), position_tolerance_m=POSITION_TOL_M,
                color_tolerance=COLOR_TOL, **compare_sets(ref, colors(blob)),
                scope="World-coordinate vertex RGBA at matched bushing points only. "
                      "No material, texture, rendered segmentation or service provenance is verified.")


def controls():
    cases = {}
    for name in PINS:
        raw = source_bytes(name)
        ref = colors(raw)
        if len(ref) != 36:
            raise ValueError("Unexpected source bushing roster")
        changed = dict(ref)
        target = sorted(ref)[0]
        pos, rgba = ref[target]
        modified = rgba.copy()
        modified[:, 0] = 1 - modified[:, 0]
        changed[target] = (pos, modified)
        identity = compare_sets(ref, ref)
        mutation = compare_sets(ref, changed)
        cases[name] = dict(source_sha256=PINS[name], target=target,
                           identity_changed=identity["changed_points"],
                           mutation_changed=mutation["changed_points"],
                           mutation_unassessed=mutation["unassessed_nodes"])
    return dict(schema="daedalus.complex_bushing_color_control.v1", synthetic=True, cases=cases,
                scope="In-memory red-channel mutation, not a WEB or APP return.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=tuple(PINS), nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    if bool(args.source) != bool(args.candidate):
        parser.error("Provide both source and candidate, or neither for controls")
    print(json.dumps(compare(args.source, args.candidate.read_bytes()) if args.source else controls(),
                     indent=2, allow_nan=False))
