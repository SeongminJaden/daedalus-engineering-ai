"""Compare screw motion at source and returned key times and interval midpoints."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from scripts.audit_web_thread_clip_return import (
    ANGLE_DEG, POSITION_MM, compare as uniform_compare, component_frame,
)
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_thread_animation import animated, sample
from scripts.prepare_web_threaded_fixture import digest

MAX_KEYS = 128


def key_times(blob):
    doc, data = parse(blob)
    clip, = doc["animations"]
    times = set()
    for channel in clip["channels"]:
        sampler = clip["samplers"][channel["sampler"]]
        a = doc["accessors"][sampler["input"]]
        view = doc["bufferViews"][a["bufferView"]]
        count, offset = a["count"], a.get("byteOffset", 0)
        if (a["type"] != "SCALAR" or a["componentType"] != 5126 or view["buffer"] != 0
                or "byteStride" in view or "sparse" in a or not 2 <= count <= MAX_KEYS
                or offset < 0 or count*4 > view["byteLength"]-offset):
            raise ValueError("Unsupported or excessive key times")
        values = np.frombuffer(data, dtype="<f4", count=count,
                               offset=view.get("byteOffset", 0)+offset).astype(float)
        if (not np.isfinite(values).all() or np.any(np.diff(values) <= 0)
                or values[0] != 0 or values[-1] != 1):
            raise ValueError("Expected increasing keys spanning the clip")
        times.update(values.tolist())
    if not times or len(times) > MAX_KEYS:
        raise ValueError("Unsupported combined key count")
    return times


def compare(candidate, source=None):
    if source is None:
        source, _ = animated()
    report = dict(schema="daedalus.web_thread_keyframe_screen.v1",
                  source_sha256=digest(source), supplied_sha256=digest(candidate),
                  position_tolerance_mm=POSITION_MM, angle_tolerance_deg=ANGLE_DEG,
                  scope="Sampled local drive channels and child frames. Key and midpoint "
                        "checks do not prove continuous motion, geometry or scene fidelity.")
    try:
        if component_frame(source) != component_frame(candidate):
            raise ValueError("Driven component frames differ")
        keys = sorted(key_times(source) | key_times(candidate))
        if len(keys) > MAX_KEYS:
            raise ValueError("Excessive combined key count")
        times = sorted(set(keys) | {(a+b)/2 for a, b in zip(keys, keys[1:])})
        rows = []
        for t in times:
            p, r = sample(source, t)
            q, s = sample(candidate, t)
            rows.append(dict(time=t, position_mm=float(np.linalg.norm(p-q)*1000),
                             angle_deg=float(np.degrees(Rotation.from_matrix(r.T @ s).magnitude()))))
        position = max(row["position_mm"] for row in rows)
        angle = max(row["angle_deg"] for row in rows)
        report.update(key_times=keys, samples=rows, max_position_mm=position, max_angle_deg=angle,
                      status="within_screen" if position <= POSITION_MM and angle <= ANGLE_DEG else "outside_screen")
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        report.update(status="unresolved", reason=str(exc))
    return report


def spike_control(source):
    """Insert a brief off-axis rotation between the uniform screen's samples."""
    doc, data = parse(source)
    clip, = doc["animations"]
    channel, = [c for c in clip["channels"] if c["target"]["path"] == "rotation"]
    sampler = clip["samplers"][channel["sampler"]]
    times = sorted(key_times(source) | {.0625, .09375})
    quats = []
    for t in times:
        _, matrix = sample(source, t)
        rotation = Rotation.from_matrix(matrix)
        if t == .0625:
            rotation = Rotation.from_euler("x", 30, degrees=True) * rotation
        quats.append(rotation.as_quat())

    def append(values, kind):
        nonlocal data
        arr = np.asarray(values, dtype="<f4")
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=arr.nbytes))
        index = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(arr), type=kind,
                                     min=arr.min(axis=0).tolist(), max=arr.max(axis=0).tolist()))
        data += arr.tobytes()
        return index

    sampler["input"] = append(np.array(times)[:, None], "SCALAR")
    sampler["output"] = append(quats, "VEC4")
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


def controls():
    source, _ = animated()
    spike = spike_control(source)
    return dict(schema="daedalus.web_thread_keyframe_controls.v1",
                identity=compare(source, source),
                uniform_spike=uniform_compare(spike, source),
                keyed_spike=compare(spike, source))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
