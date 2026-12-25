"""Measure center-ray occlusion for the synthetic animated workcell source."""
import hashlib
import json

import numpy as np
import trimesh

from scripts.prepare_complex_workcell_motion import SOURCE, TRACKS, build, sample

CAMERA = [.025, 1.3, 1.0]


def first_hit(triangles, origin, direction, *, with_index=False):
    """Return distance to the first double-sided triangle along a unit ray."""
    triangles = np.asarray(triangles, dtype=float)
    origin, direction = np.asarray(origin, dtype=float), np.asarray(direction, dtype=float)
    if (triangles.ndim != 3 or triangles.shape[1:] != (3,3) or not np.isfinite(triangles).all()
            or origin.shape != (3,) or not np.isfinite(origin).all()):
        raise ValueError("Invalid triangles or origin")
    if direction.shape != (3,) or not np.isclose(np.linalg.norm(direction), 1):
        raise ValueError("Expected a unit ray")
    nearest, index, offset = np.inf, None, 0
    for chunk in np.array_split(triangles, max(1, (len(triangles)+32767)//32768)):
        a, b, c = chunk[:,0], chunk[:,1], chunk[:,2]
        e1, e2 = b-a, c-a
        p = np.cross(direction, e2)
        det = np.einsum("ij,ij->i",e1,p)
        valid = np.abs(det)>1e-12
        inv = np.zeros_like(det)
        inv[valid] = 1/det[valid]
        delta = origin-a
        u = np.einsum("ij,ij->i",delta,p)*inv
        q = np.cross(delta,e1)
        v = np.einsum("ij,j->i",q,direction)*inv
        t = np.einsum("ij,ij->i",e2,q)*inv
        valid &= (u>=-1e-10)&(v>=-1e-10)&(u+v<=1+1e-10)&(t>1e-8)
        if valid.any():
            local = int(np.argmin(np.where(valid,t,np.inf)))
            if t[local] < nearest:
                nearest, index = float(t[local]), offset+local
        offset += len(chunk)
    return (nearest,index) if with_index else nearest


def audit(camera=CAMERA):
    animated, _ = build()
    scene = trimesh.load_scene(SOURCE, process=False)
    static, moving, centers = [], {}, {}
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        if name in TRACKS:
            moving[name] = np.asarray(mesh.triangles)
            centers[name] = mesh.bounds.mean(axis=0)
        else:
            static.append((name,np.asarray(mesh.triangles)))
    if set(moving)!=set(TRACKS):
        raise ValueError("Missing moving targets")
    origin = np.asarray(camera,dtype=float)
    if origin.shape != (3,) or not np.isfinite(origin).all():
        raise ValueError("Invalid camera origin")
    static_triangles = np.concatenate([tri for _,tri in static])
    static_ends = np.cumsum([len(tri) for _,tri in static])
    rows = []
    for time in (0,.125,.25,.5,.75,.875,1):
        offsets = sample(animated,time)
        for name in TRACKS:
            center = centers[name]+offsets[name]
            direction = center-origin
            direction /= np.linalg.norm(direction)
            target = first_hit(moving[name]+offsets[name],origin,direction)
            if not np.isfinite(target):
                raise ValueError("Center ray misses target surface")
            blocker, face = first_hit(static_triangles,origin,direction,with_index=True)
            blocker_name = static[int(np.searchsorted(static_ends,face,side="right"))][0] if face is not None else None
            for other in TRACKS:
                if other==name:
                    continue
                hit = first_hit(moving[other]+offsets[other],origin,direction)
                if hit<blocker:
                    blocker, blocker_name = hit, other
            occluded = blocker < target-1e-7
            rows.append(dict(time_s=time,node=name,target_hit_m=target,
                             nearest_other_hit_m=blocker if np.isfinite(blocker) else None,
                             other_surface=blocker_name,center_ray_occluded=bool(occluded)))
    return dict(schema="daedalus.workcell_motion_visibility.v1",
                animated_sha256=hashlib.sha256(animated).hexdigest(),camera_eye_m=origin.tolist(),rows=rows,
                scope="Opaque double-sided source triangles and center rays only. No rendered visibility or service output.")


def compare_views():
    views = {"original":CAMERA, "elevated":[.025,1.7,.3], "reverse":[.025,1.3,-1.]}
    results = {}
    for name, eye in views.items():
        report = audit(eye)
        counts = {node:sum(not r["center_ray_occluded"] for r in report["rows"] if r["node"]==node)
                  for node in TRACKS}
        results[name] = dict(eye_m=eye,clear_samples_by_pin=counts,
                             occluded_samples=[dict(time_s=r["time_s"],node=r["node"],surface=r["other_surface"])
                                               for r in report["rows"] if r["center_ray_occluded"]])
    score = max(min(r["clear_samples_by_pin"].values()) for r in results.values())
    return dict(schema="daedalus.workcell_motion_views.v1",views=results,
                best_minimum_clear_sample_views=[n for n,r in results.items()
                                                 if min(r["clear_samples_by_pin"].values())==score],
                scope="Three prescribed camera origins, seven center rays per pin. No field of view or camera mounting checks.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-views",action="store_true")
    args = parser.parse_args()
    print(json.dumps(compare_views() if args.compare_views else audit(),indent=2,allow_nan=False))
