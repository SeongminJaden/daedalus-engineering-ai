"""Compare sampled radial thread gaps in an explicitly supplied animated GLB."""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_web_thread_clip_return import component_frame, frozen_channel
from scripts.audit_web_threaded_fixture import radial_hits
from scripts.prepare_animated_slide import parse
from scripts.prepare_web_thread_animation import animated, sample
from scripts.prepare_web_threaded_fixture import LENGTH, STATIONS, digest

TIMES = (0., .25, .5, .75, 1.)
GAP_SCREEN_MM = .01


def sections(blob):
    doc, _ = parse(blob)
    nodes = doc["nodes"]
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    for name in ("thread-drive-0", "thread-screw-0", "thread-nut-0"):
        indices = [i for i, n in enumerate(nodes) if n.get("name") == name]
        if len(indices) != 1:
            raise ValueError("Missing or ambiguous " + name)
        idx = indices[0]
        if name != "thread-screw-0" and (idx not in roots or any(
                idx in n.get("children", []) for n in nodes)):
            raise ValueError("Expected scene-root drive and nut")
    component_frame(blob)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    drive = scene.graph["thread-drive-0"][0]
    p, r = sample(blob, 0.)
    if not np.allclose(drive[:3, :3], r, atol=1e-6) or not np.allclose(drive[:3, 3], p, atol=1e-6):
        raise ValueError("Initial drive frame differs from sampled pose")
    def world(name):
        matrix, geom = scene.graph[name]
        return scene.geometry[geom].copy().apply_transform(matrix)
    screw, nut = world("thread-screw-0"), world("thread-nut-0")
    center = np.array(STATIONS[0])
    angles = (np.arange(24) + .37) * 2*np.pi/24
    planes = [.75 + LENGTH*f for f in (.25, .75)]
    nuts = [radial_hits(nut, y, center, angles) for y in planes]
    inverse = np.linalg.inv(drive)
    output = []
    for t in TIMES:
        p, r = sample(blob, t)
        pose = np.eye(4)
        pose[:3, :3], pose[:3, 3] = r, p
        moved = screw.copy().apply_transform(pose @ inverse)
        for y, ns in zip(planes, nuts, strict=True):
            ss = radial_hits(moved, y, center, angles)
            gaps = np.array([min(n)-max(s) for s, n in zip(ss, ns, strict=True)])*1000
            output.append((t, y, gaps))
    return output


def compare(candidate, source=None):
    if source is None:
        source, _ = animated()
    result = dict(schema="daedalus.web_thread_return_clearance.v1",
                  source_sha256=digest(source), supplied_sha256=digest(candidate),
                  gap_screen_mm=GAP_SCREEN_MM,
                  scope="Sampled radial section gaps on one synthetic fastener. "
                        "No continuous collision, manufacturing qualification or service attribution.")
    try:
        a, b = sections(source), sections(candidate)
        rows = []
        for (t, y, ref), (_, _, gaps) in zip(a, b, strict=True):
            rows.append(dict(time=t, section_y_m=y, rays=len(gaps),
                             source_min_mm=float(ref.min()), supplied_min_mm=float(gaps.min()),
                             supplied_negative_samples=int((gaps < 0).sum()),
                             max_gap_error_mm=float(np.abs(gaps-ref).max())))
        error = max(r["max_gap_error_mm"] for r in rows)
        result.update(samples=rows, max_gap_error_mm=error,
                      status="within_screen" if error <= GAP_SCREEN_MM else "outside_screen")
    except (ValueError, KeyError, IndexError, TypeError, struct.error, np.linalg.LinAlgError) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def controls():
    source, _ = animated()
    return dict(schema="daedalus.web_thread_return_clearance_controls.v1",
                identity=compare(source, source),
                frozen_translation=compare(frozen_channel(source, "translation"), source))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
