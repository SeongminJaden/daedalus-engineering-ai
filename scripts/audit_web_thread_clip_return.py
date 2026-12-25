"""Screen rigid screw motion in a returned GLB against the synthetic source clip."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_thread_animation import animated, sample
from scripts.prepare_web_threaded_fixture import digest

TIMES = tuple(np.linspace(0, 1, 9))
POSITION_MM = 0.01
ANGLE_DEG = 0.01


def component_frame(blob):
    doc, _ = parse(blob)
    nodes = doc["nodes"]
    parents = [n for n in nodes if n.get("name") == "thread-drive-0"]
    if len(parents) != 1:
        raise ValueError("Missing or ambiguous drive")
    children = [nodes[i] for i in parents[0].get("children", [])]
    if sorted(n.get("name", "") for n in children) != ["thread-head-0", "thread-screw-0"]:
        raise ValueError("Unexpected driven components")
    # The clip screen assumes the original component coordinate frames.
    return {n["name"]: [n.get(k) for k in ("matrix", "translation", "rotation", "scale")]
            for n in children}


def compare(candidate, source=None):
    if source is None:
        source, _ = animated()
    result = dict(schema="daedalus.web_thread_clip_return.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), position_tolerance_mm=POSITION_MM,
                  angle_tolerance_deg=ANGLE_DEG,
                  scope="Local drive animation channels and child frames only. Mesh geometry, "
                        "scene placement and service processing require separate checks.")
    try:
        if component_frame(source) != component_frame(candidate):
            raise ValueError("Driven component frames differ")
        rows = []
        for t in TIMES:
            p, r = sample(source, float(t))
            q, s = sample(candidate, float(t))
            rows.append(dict(time=float(t), position_mm=float(np.linalg.norm(p-q)*1000),
                             angle_deg=float(np.degrees(Rotation.from_matrix(r.T @ s).magnitude()))))
        position = max(row["position_mm"] for row in rows)
        angle = max(row["angle_deg"] for row in rows)
        result.update(samples=rows, max_position_mm=position, max_angle_deg=angle,
                      status="within_screen" if position <= POSITION_MM and angle <= ANGLE_DEG else "outside_screen")
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def frozen_channel(blob, path):
    """Construct a local negative control without changing the other channel."""
    doc, raw = parse(blob)
    clip, = doc["animations"]
    channel, = [c for c in clip["channels"] if c["target"]["path"] == path]
    accessor = doc["accessors"][clip["samplers"][channel["sampler"]]["output"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    width = {"translation": 3, "rotation": 4}[path]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    data = bytearray(raw)
    values = np.frombuffer(data, dtype="<f4", count=accessor["count"]*width,
                           offset=offset).reshape(-1, width)
    values[:] = values[0].copy()
    accessor["min"] = values.min(axis=0).tolist()
    accessor["max"] = values.max(axis=0).tolist()
    return encode(doc, bytes(data))


def controls():
    source, _ = animated()
    return dict(schema="daedalus.web_thread_clip_controls.v1",
                identity=compare(source, source),
                frozen_rotation=compare(frozen_channel(source, "rotation"), source),
                frozen_translation=compare(frozen_channel(source, "translation"), source))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    result = compare(args.candidate.read_bytes()) if args.candidate else controls()
    print(json.dumps(result, indent=2, allow_nan=False))
