"""Check masked target rays against other static workcell geometry."""
import hashlib
import json

import numpy as np

from scripts import compare_web_mask_camera as compare
from scripts.audit_web_scene_raster import scene_parts


def first_depths(triangles, rays, axis, near, far):
    triangles, rays = np.asarray(triangles,float), np.asarray(rays,float)
    if (axis not in (0,1,2) or not np.isfinite(near) or not np.isfinite(far) or near >= far
            or triangles.ndim != 3 or triangles.shape[1:] != (3,3) or rays.ndim != 2
            or rays.shape[1] != 2 or not np.isfinite(triangles).all() or not np.isfinite(rays).all()):
        raise ValueError("Invalid ray geometry or depth interval")
    if not len(triangles) or not len(rays):
        return np.full(len(rays), np.inf), 0
    axes = [i for i in range(3) if i != axis]
    # Reject triangles outside the ray bundle before testing intersections.
    xy = triangles[:,:,axes]
    keep = ((xy.max(axis=1) >= rays.min(axis=0)).all(axis=1)
            & (xy.min(axis=1) <= rays.max(axis=0)).all(axis=1)
            & (triangles[:,:,axis].max(axis=1) > near)
            & (triangles[:,:,axis].min(axis=1) < far))
    triangles, xy = triangles[keep], xy[keep]
    if len(triangles)*len(rays) > 50_000_000:
        raise ValueError("Ray bundle exceeds local work budget")
    a, e, f = xy[:,0], xy[:,1]-xy[:,0], xy[:,2]-xy[:,0]
    det = e[:,0]*f[:,1]-e[:,1]*f[:,0]
    valid = np.abs(det) > 1e-15
    inv = np.divide(1.,det,out=np.zeros_like(det),where=valid)
    hits = []
    for ray in rays:
        d = ray-a
        u = (d[:,0]*f[:,1]-d[:,1]*f[:,0])*inv
        v = (e[:,0]*d[:,1]-e[:,1]*d[:,0])*inv
        z = (1-u-v)*triangles[:,0,axis]+u*triangles[:,1,axis]+v*triangles[:,2,axis]
        hit = valid & (u>=0) & (v>=0) & (u+v<=1) & (z>near) & (z<far)
        hits.append(float(z[hit].min()) if hit.any() else np.inf)
    return np.array(hits), len(triangles)


def blockers(triangles, rays, axis, near, far):
    depths, count = first_depths(triangles, rays, axis, near, far)
    return np.isfinite(depths), count


def audit():
    blob = compare.camera.source_blob()
    target, uv, alpha, cutoff, factor = compare.surface(blob)
    parts = scene_parts(blob)
    name = compare.camera.mask.NAME
    if name not in parts:
        raise ValueError("Missing target in scene")
    world, _ = parts[name]
    if not (np.allclose(world.min(axis=0),target.min(axis=(0,1)),atol=1e-7,rtol=0)
            and np.allclose(world.max(axis=0),target.max(axis=(0,1)),atol=1e-7,rtol=0)):
        raise ValueError("Target coordinate frames disagree")
    grid = (np.arange(32)+.5)/32
    views = {}
    for view,axis in (("axial",1),("side",0)):
        projected = target[:,:,[i for i in range(3) if i != axis]]
        lo, hi = projected.min(axis=(0,1)), projected.max(axis=(0,1))
        rays = np.array([lo+(hi-lo)*[x,y] for x in grid for y in grid])
        _, states = compare.camera.trace(target,uv,alpha,rays,cutoff,axis,factor,True)
        near, far = float(target[:,:,axis].min()-.1), float(target[:,:,axis].max()+.01)
        through = np.array([s=="through_mask" for s in states])
        selected = rays[through]
        blocked = np.zeros(len(selected),dtype=bool)
        owners, tested = {}, 0
        axes = [i for i in range(3) if i != axis]
        if len(selected):
            for owner,(vertices,faces) in parts.items():
                if owner == name:
                    continue
                low, high = vertices.min(axis=0), vertices.max(axis=0)
                if (high[axis] <= near or low[axis] >= far or np.any(high[axes] < selected.min(axis=0))
                        or np.any(low[axes] > selected.max(axis=0))):
                    continue
                hit, count = blockers(vertices[faces],selected,axis,near,far)
                tested += count
                if hit.any():
                    owners[owner] = int(hit.sum())
                    blocked |= hit
        views[view] = dict(rays=len(rays), other_triangles_in_bundle=tested,
                           through_target_mask=int(through.sum()),
                           through_mask_blocked_by_other=int(blocked.sum()),
                           virtual_plane_reached=int((~blocked).sum()), blocking_nodes=owners)
    return dict(schema="daedalus.web_mask_scene.v1", source_sha256=hashlib.sha256(blob).hexdigest(),
                target=name, views=views,
                scope="Orthographic rays through one double-sided masked target to a virtual plane. "
                      "Other static scene triangles are treated as opaque. This is not a rendered "
                      "image, a collision test or a WEB service result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
