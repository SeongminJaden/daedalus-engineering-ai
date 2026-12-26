"""Screen linear animation key reduction on the selected workcell bank."""
import copy
import hashlib
import json

import numpy as np

from scripts import plan_web_bushing_bank as bank
from scripts.audit_complex_workcell_motion_return import tracks
from scripts.bound_web_workcell_static_sweep import rigid_scene
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS

UNIFORM_COUNTS = (3, 4, 5, 6, 9)
ERROR_LIMIT_MM = .1


def positions(track, times):
    _, keys, xyz = track
    return np.column_stack([np.interp(times, keys, xyz[:, i]) for i in range(3)])


def deviation(reference, supplied):
    # Difference is linear between the union of knots. Its norm is convex there.
    times = sorted({0., 1., *map(float, reference[1]), *map(float, supplied[1])})
    errors = np.linalg.norm(positions(reference, times)-positions(supplied, times), axis=1)*1000
    worst = int(np.argmax(errors))
    return dict(max_error_mm=float(errors[worst]), worst_time_s=times[worst])


def minimal_knots(track, tolerance_mm):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Invalid tolerance")
    _, times, xyz = track
    if len(times) < 2 or times[0] != 0 or times[-1] != 1 or len(times) > 17:
        raise ValueError("Expected bounded endpoint-anchored track")
    # Dynamic programming over original knots, preserving both endpoints.
    paths = [None]*len(times)
    paths[0] = [0]
    for end in range(1, len(times)):
        choices = []
        for start in range(end):
            t = times[start:end+1]
            alpha = ((t-times[start])/(times[end]-times[start]))[:, None]
            interpolated = xyz[start]+alpha*(xyz[end]-xyz[start])
            error = np.linalg.norm(interpolated-xyz[start:end+1], axis=1).max()*1000
            if paths[start] is not None and error <= tolerance_mm:
                choices.append(paths[start]+[end])
        paths[end] = min(choices, key=lambda p:(len(p), p)) if choices else None
    if paths[-1] is None:
        raise ValueError("No valid knot path")
    return times[paths[-1]], xyz[paths[-1]]


def encode_tracks(blob, selected):
    rigid_scene(blob)
    doc, binary = parse(blob)
    if len(doc["buffers"]) != 1 or doc["buffers"][0].get("uri"):
        raise ValueError("Expected a single embedded buffer")
    clip, = doc["animations"]
    clip["samplers"], clip["channels"] = [], []

    def append(values, kind):
        nonlocal binary
        arr = np.asarray(values, dtype="<f4")
        if kind == "SCALAR":
            arr = arr.reshape(-1, 1)
        binary += bytes(-len(binary) % 4)
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(binary), byteLength=arr.nbytes))
        index = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(arr),
                                      type=kind, min=arr.min(axis=0).tolist(), max=arr.max(axis=0).tolist()))
        binary += arr.tobytes()
        return index

    for name in TRACKS:
        times, xyz = selected[name]
        node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == name]
        sampler = len(clip["samplers"])
        clip["samplers"].append(dict(input=append(times, "SCALAR"), output=append(xyz, "VEC3"),
                                     interpolation="LINEAR"))
        clip["channels"].append(dict(sampler=sampler, target=dict(node=node, path="translation")))
    doc["buffers"][0]["byteLength"] = len(binary)
    return encode(doc, binary)


def audit():
    source, manifest = bank.choose.export.candidate()
    base = bank.build(source, 12)
    digest = lambda blob: hashlib.sha256(blob).hexdigest()
    checks = bank.local_checks(digest(base), manifest["glb_sha256"])
    reference = tracks(base)
    if any(t is None for t in reference.values()):
        raise ValueError("Unresolved source tracks")
    rows = []
    modes = [(f"uniform_{count}", {n:(np.linspace(0, 1, count), positions(t, np.linspace(0, 1, count)))
                                  for n, t in reference.items()}) for count in UNIFORM_COUNTS]
    modes.append(("minimum_original_knots", {n:minimal_knots(t, ERROR_LIMIT_MM) for n, t in reference.items()}))
    for mode, selected in modes:
        candidate = encode_tracks(base, selected)
        actual = tracks(candidate)
        errors = {n:deviation(reference[n], actual[n]) for n in TRACKS}
        worst = max(r["max_error_mm"] for r in errors.values())
        pair_loss = sum(r["max_error_mm"] for r in errors.values())
        static_lower = checks["minimum_swept_lower_bound_mm"]-worst
        pair_lower = checks["pin_pair_lower_bound_mm"]-pair_loss
        rows.append(dict(mode=mode, sha256=digest(candidate), glb_bytes=len(candidate),
                         keys={n:len(actual[n][1]) for n in TRACKS}, errors=errors,
                         static_lower_bound_mm=max(0., static_lower), pair_lower_bound_mm=max(0., pair_lower),
                         passes=worst <= ERROR_LIMIT_MM and static_lower > 0 and pair_lower > 0))
    return dict(schema="daedalus.web_keyframe_reduction.v1", source_sha256=manifest["glb_sha256"],
                bank_sha256=digest(base), bank_bytes=len(base), error_limit_mm=ERROR_LIMIT_MM,
                source_keys={n:len(reference[n][1]) for n in TRACKS}, rows=rows,
                scope="Exact piecewise-linear translation error at union knots. Clearance bounds subtract "
                      "worst motion error from the pinned bank surface bounds. New GLB accessors are "
                      "appended; unused old accessors remain, so file size is not an optimized size. "
                      "No WEB service result or contact dynamics are measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
