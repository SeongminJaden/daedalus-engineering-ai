"""Measure sampled triangle-surface distances from workcell pins to the screen."""
import argparse
import hashlib
from functools import lru_cache
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_web_visibility_return import at_time, geometry
from scripts.prepare_complex_workcell_motion import TRACKS
from scripts.prepare_web_occlusion_workcell import SCREEN, prepare


def triangle_gap(a, b):
    """Minimum Euclidean distance between two finite nondegenerate triangles."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != (3, 3) or b.shape != (3, 3) or not np.isfinite([a,b]).all():
        raise ValueError("Expected finite triangles")
    if min(np.linalg.norm(np.cross(t[1]-t[0], t[2]-t[0])) for t in (a,b)) <= 1e-16:
        raise ValueError("Degenerate triangle")

    def intersects(p, q, t):
        d, e1, e2 = q-p, t[1]-t[0], t[2]-t[0]
        h = np.cross(d, e2)
        det = np.dot(e1, h)
        if abs(det) < 1e-15:
            return False
        s = p-t[0]
        u = np.dot(s, h)/det
        v = np.dot(d, np.cross(s, e1))/det
        z = np.dot(e2, np.cross(s, e1))/det
        return -1e-12 <= u and -1e-12 <= v and u+v <= 1+1e-12 and 0 <= z <= 1

    edges = lambda t: [(t[i], t[(i+1)%3]) for i in range(3)]
    if any(intersects(p,q,b) for p,q in edges(a)) or any(intersects(p,q,a) for p,q in edges(b)):
        return 0.
    distances = []
    for t, points in ((a,b),(b,a)):
        closest = trimesh.triangles.closest_point(np.repeat(t[None,:,:],3,axis=0), points)
        distances.extend(np.linalg.norm(points-closest,axis=1))
    def segment_distance(p, q, r, s):
        u, v, w = q-p, s-r, p-r
        uu, vv, uv = np.dot(u,u), np.dot(v,v), np.dot(u,v)
        candidates = []
        for point, start, direction in ((p,r,v),(q,r,v),(r,p,u),(s,p,u)):
            t = np.clip(np.dot(point-start,direction)/np.dot(direction,direction),0,1)
            candidates.append(np.linalg.norm(point-(start+t*direction)))
        det = uu*vv-uv*uv
        if det > 1e-14*uu*vv:
            x = (uv*np.dot(v,w)-vv*np.dot(u,w))/det
            y = (uu*np.dot(v,w)-uv*np.dot(u,w))/det
            if 0 <= x <= 1 and 0 <= y <= 1:
                candidates.append(np.linalg.norm(w+x*u-y*v))
        return min(candidates)
    distances.extend(segment_distance(p,q,r,s) for p,q in edges(a) for r,s in edges(b))
    return float(min(distances))


def screen_triangles(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    if SCREEN not in scene.graph.nodes_geometry:
        return None
    transform, name = scene.graph[SCREEN]
    mesh = scene.geometry[name].copy()
    mesh.apply_transform(transform)
    return np.asarray(mesh.triangles)


def audit(blob, times=(0., .25, .5, .75, 1.)):
    if (not times or len(times)>17 or len(set(times))!=len(times)
            or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times)):
        raise ValueError("Expected up to 17 distinct clip times in [0,1]")
    source, _ = prepare()
    motion = geometry(blob)
    screen = screen_triangles(blob)
    result = dict(schema="daedalus.web_screen_clearance.v1",
                  source_sha256=hashlib.sha256(source).hexdigest(),
                  supplied_sha256=hashlib.sha256(blob).hexdigest(), rows=[],
                  scope="Exact triangle-surface distance at listed poses only. A renamed screen "
                        "is unresolved. No swept clearance, solid containment or contact dynamics.")
    if screen is None:
        return dict(result,status="unresolved",reason="screen_name_not_found")
    pair_budget = 0
    for time in times:
        pins = at_time(motion,time)[1]
        for name in TRACKS:
            triangles = pins[name][1]
            pair_budget += len(triangles)*len(screen)
            if len(triangles)*len(screen) > 50_000 or pair_budget > 250_000:
                raise ValueError("Triangle pair budget exceeded")
            gap = min(triangle_gap(a,b) for a in triangles for b in screen)
            result["rows"].append(dict(time_s=time,node=name,surface_gap_mm=gap*1000))
    return dict(result,status="measured")


@lru_cache(maxsize=4)
def source_audit(times):
    source, _ = prepare()
    return audit(source, times)


def compare(blob, times=(0., .25, .5, .75, 1.)):
    times = tuple(times)
    baseline = source_audit(times)
    supplied = audit(blob, times)
    rows = []
    if supplied["status"] == "measured":
        for a, b in zip(baseline["rows"], supplied["rows"]):
            if (a["time_s"], a["node"]) != (b["time_s"], b["node"]):
                raise ValueError("Mismatched pose roster")
            rows.append(dict(**b, source_gap_mm=a["surface_gap_mm"],
                             difference_mm=b["surface_gap_mm"]-a["surface_gap_mm"]))
    return dict(schema="daedalus.web_screen_clearance_comparison.v1",
                source_sha256=baseline["source_sha256"], supplied_sha256=supplied["supplied_sha256"],
                status=supplied["status"], rows=rows, scope=supplied["scope"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()), indent=2, allow_nan=False))
