"""Measure moving-pin surface clearance against the complete static workcell."""
import argparse
from bisect import bisect_right
from functools import lru_cache
import io
import hashlib
import heapq
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_web_screen_clearance import triangle_gap
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.prepare_complex_workcell_motion import TRACKS, build

TIMES = (.25, .5, .75)
PAIR_LIMIT = 20_000


class SurfaceTree:
    """AABB hierarchy over fixed triangles. Bounds only prune exact tests."""
    def __init__(self, triangles):
        self.triangles = np.asarray(triangles, dtype=float)
        if (self.triangles.ndim != 3 or self.triangles.shape[1:] != (3, 3)
                or not len(self.triangles) or not np.isfinite(self.triangles).all()):
            raise ValueError("Expected finite nonempty fixed triangles")
        self.lo = self.triangles.min(axis=1)
        self.hi = self.triangles.max(axis=1)
        centers = (self.lo + self.hi) / 2
        self.nodes = []

        def build_node(indices):
            index = len(self.nodes)
            lo, hi = self.lo[indices].min(axis=0), self.hi[indices].max(axis=0)
            self.nodes.append(None)
            if len(indices) <= 32:
                self.nodes[index] = (lo, hi, indices, None)
            else:
                axis = int(np.argmax(hi-lo))
                mid = len(indices)//2
                order = np.argpartition(centers[indices, axis], mid)
                left = build_node(indices[order[:mid]])
                right = build_node(indices[order[mid:]])
                self.nodes[index] = (lo, hi, None, (left, right))
            return index

        build_node(np.arange(len(self.triangles)))

    def gap(self, moving, pair_limit=PAIR_LIMIT):
        moving = np.asarray(moving, dtype=float)
        if (moving.ndim != 3 or moving.shape[1:] != (3, 3) or not len(moving)
                or not np.isfinite(moving).all() or type(pair_limit) is not int or pair_limit <= 0):
            raise ValueError("Expected finite moving triangles and positive pair limit")
        best, witness, count = float("inf"), None, 0
        for i, tri in enumerate(moving):
            lo, hi = tri.min(axis=0), tri.max(axis=0)

            def lower(a, b):
                return float(np.linalg.norm(np.maximum(np.maximum(a-hi, lo-b), 0)))

            queue = [(0., 0)]
            while queue:
                distance, node = heapq.heappop(queue)
                if distance > best + 1e-12:
                    break
                a, b, indices, children = self.nodes[node]
                if children is not None:
                    for child in children:
                        ca, cb, _, _ = self.nodes[child]
                        d = lower(ca, cb)
                        if d <= best + 1e-12:
                            heapq.heappush(queue, (d, child))
                    continue
                deltas = np.maximum(np.maximum(self.lo[indices]-hi, lo-self.hi[indices]), 0)
                bounds = np.linalg.norm(deltas, axis=1)
                for k in np.argsort(bounds):
                    if bounds[k] > best + 1e-12:
                        break
                    if count >= pair_limit:
                        return dict(status="unresolved", reason="triangle_pair_budget", tested_pairs=count)
                    j = int(indices[k])
                    distance = triangle_gap(tri, self.triangles[j])
                    count += 1
                    if distance < best:
                        best, witness = distance, (i, j)
                    if best == 0:
                        return dict(status="measured", gap_mm=0., moving_triangle=i,
                                    fixed_triangle=j, tested_pairs=count)
        return dict(status="measured", gap_mm=best*1000, moving_triangle=witness[0],
                    fixed_triangle=witness[1], tested_pairs=count)



def fixed_roster(blob):
    """Match geometry()'s concatenation order to named static mesh instances."""
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    ends, names, count = [], [], 0
    for name in sorted(scene.graph.nodes_geometry):
        if name in TRACKS:
            continue
        _, geom = scene.graph[name]
        count += len(scene.geometry[geom].faces)
        ends.append(count)
        names.append(name)
    return ends, names

def audit(blob, times=TIMES):
    times = tuple(times)
    if (not times or len(times)>5 or len(set(times)) != len(times)
            or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times)):
        raise ValueError("Expected up to five distinct clip times in [0,1]")
    source, _ = build()
    result = dict(schema="daedalus.web_workcell_static_clearance.v1",
                  source_sha256=hashlib.sha256(source).hexdigest(),
                  supplied_sha256=hashlib.sha256(blob).hexdigest(), times_s=list(times),
                  scope="Exact triangle-surface distances at sampled poses only. "
                        "The static scene excludes the two moving pins. Zero can indicate "
                        "touching or crossing; solid containment and swept clearance are unassessed.")
    try:
        scene = geometry(blob)
        fixed = scene[0]
        if len(fixed) > 600_000:
            raise ValueError("Static triangle budget exceeded")
        ends, names = fixed_roster(blob)
        if not ends or ends[-1] != len(fixed):
            raise ValueError("Static triangle roster mismatch")
        tree = SurfaceTree(fixed)
        rows = []
        for time in times:
            _, pins = at_time(scene, time)
            for name in TRACKS:
                row = tree.gap(pins[name][1])
                if row["status"] == "measured":
                    row["fixed_node"] = names[bisect_right(ends, row["fixed_triangle"])]
                rows.append(dict(time_s=time, node=name, **row))
        status = "measured" if all(r["status"] == "measured" for r in rows) else "unresolved"
        return dict(result, status=status, fixed_triangles=len(fixed), rows=rows)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc), rows=[])


@lru_cache(maxsize=3)
def baseline(times):
    source, _ = build()
    return audit(source, times)


def compare(blob, times=TIMES):
    times = tuple(times)
    reference = baseline(times)
    supplied = audit(blob, times)
    rows = []
    if reference["status"] == supplied["status"] == "measured":
        for a, b in zip(reference["rows"], supplied["rows"], strict=True):
            if (a["time_s"], a["node"]) != (b["time_s"], b["node"]):
                raise ValueError("Static clearance roster mismatch")
            rows.append(dict(time_s=b["time_s"], node=b["node"], source_gap_mm=a["gap_mm"],
                             supplied_gap_mm=b["gap_mm"], difference_mm=b["gap_mm"]-a["gap_mm"],
                             source_fixed_node=a["fixed_node"], supplied_fixed_node=b["fixed_node"]))
    return dict(schema="daedalus.web_workcell_static_clearance_comparison.v1",
                source_sha256=reference["source_sha256"], supplied_sha256=supplied["supplied_sha256"],
                status="measured" if rows else "unresolved", rows=rows,
                source=reference, supplied=supplied,
                scope="Sampled unsigned surface distances to static workcell meshes. "
                      "No solid containment, continuous clearance or service result is established.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    source, _ = build()
    print(json.dumps(compare(args.candidate.read_bytes() if args.candidate else source),
                     indent=2, allow_nan=False))
