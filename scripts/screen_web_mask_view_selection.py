"""Find synthetic camera directions that expose a masked target in the full scene."""
import hashlib
import json

import numpy as np

from scripts import compare_web_mask_camera as compare
from scripts.audit_web_scene_raster import scene_parts
from scripts.screen_web_mask_scene import first_depths


def frame(direction):
    d = np.asarray(direction, float)
    if d.shape != (3,) or not np.isfinite(d).all() or np.linalg.norm(d) == 0:
        raise ValueError("Invalid camera direction")
    d = d/np.linalg.norm(d)
    up = np.array([0.,1.,0.]) if abs(d[1]) < .9 else np.array([0.,0.,1.])
    u = np.cross(up,d)
    u /= np.linalg.norm(u)
    v = np.cross(d,u)
    return np.column_stack((u,v,d))


def screen(target, uv, alpha, cutoff, factor, parts, target_name, direction, size=24):
    if type(size) is not int or not 2 <= size <= 32:
        raise ValueError("Grid outside local budget")
    basis = frame(direction)
    tri = np.asarray(target) @ basis
    low, high = tri[:,:,:2].min(axis=(0,1)), tri[:,:,:2].max(axis=(0,1))
    grid = (np.arange(size)+.5)/size
    rays = np.array([low+(high-low)*[x,y] for x in grid for y in grid])
    _, states = compare.camera.trace(tri,uv,alpha,rays,cutoff,2,factor,True)
    selected = rays[np.array([s=="through_mask" for s in states])]
    blocked = np.zeros(len(selected), dtype=bool)
    if len(selected):
        near, far = float(tri[:,:,2].min()-.1), float(tri[:,:,2].max()+.01)
        for owner, (vertices, faces) in parts.items():
            if owner == target_name:
                continue
            projected = vertices @ basis
            lo, hi = projected.min(axis=0), projected.max(axis=0)
            if (hi[2] <= near or lo[2] >= far or (hi[:2] < selected.min(axis=0)).any()
                    or (lo[:2] > selected.max(axis=0)).any()):
                continue
            depths, _ = first_depths(projected[faces],selected,2,near,far)
            blocked |= np.isfinite(depths)
    return dict(rays=len(rays), through_target_mask=len(selected),
                blocked_by_scene=int(blocked.sum()), exposed_to_virtual_plane=int((~blocked).sum()))


def audit():
    blob = compare.camera.source_blob()
    target, uv, alpha, cutoff, factor = compare.surface(blob)
    parts = scene_parts(blob)
    name = compare.camera.mask.NAME
    vertices, _ = parts[name]
    if not (np.allclose(vertices.min(axis=0),target.min(axis=(0,1)),atol=1e-7,rtol=0)
            and np.allclose(vertices.max(axis=0),target.max(axis=(0,1)),atol=1e-7,rtol=0)):
        raise ValueError("Target coordinate frames disagree")
    directions = {f"azimuth_{angle:03}": [float(np.cos(np.deg2rad(angle))),0.,
                                         float(np.sin(np.deg2rad(angle)))] for angle in range(0,360,45)}
    directions.update(axial_positive=[0.,1.,0.],axial_negative=[0.,-1.,0.])
    views = {key: dict(direction=d, **screen(target,uv,alpha,cutoff,factor,parts,name,d))
             for key,d in directions.items()}
    best = max(row["exposed_to_virtual_plane"] for row in views.values())
    return dict(schema="daedalus.web_mask_view_selection.v1",source_sha256=hashlib.sha256(blob).hexdigest(),
                target=name, grid_size=24, views=views,
                best_sampled_views=[k for k,v in views.items() if v["exposed_to_virtual_plane"]==best] if best else [],
                scope="Orthographic local source screen with other surfaces treated as opaque. "
                      "Counts depend on grid and view. No rendering, service output or physical visibility is verified.")


if __name__ == "__main__":
    print(json.dumps(audit(),indent=2,allow_nan=False))
