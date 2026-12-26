"""Resolve the first opaque scene owner behind a masked synthetic target."""
from collections import Counter
import hashlib
import json

import numpy as np

from scripts import compare_web_mask_camera as compare
from scripts.audit_web_scene_raster import scene_parts
from scripts.screen_web_mask_scene import first_depths


def depth_order(owners, ray_count, tolerance=1e-9):
    """Compare per-owner first intersections. Equal depths remain ambiguous."""
    if not np.isfinite(tolerance) or tolerance < 0 or ray_count < 0:
        raise ValueError("Invalid depth tolerance or ray count")
    if not owners:
        return dict(first_owner={}, unblocked=ray_count, ambiguous=0, minimum_owner_gap_mm=None)
    names = sorted(owners)
    depths = np.asarray([owners[name] for name in names], float)
    if (depths.shape != (len(names), ray_count) or np.isnan(depths).any()
            or np.isneginf(depths).any()):
        raise ValueError("Invalid owner depths")
    counts = Counter()
    unblocked = ambiguous = 0
    gaps = []
    for column in depths.T:
        order = np.argsort(column)
        if not np.isfinite(column[order[0]]):
            unblocked += 1
            continue
        gap = column[order[1]]-column[order[0]] if len(order) > 1 else np.inf
        if np.isfinite(gap):
            gaps.append(float(gap))
        if gap <= tolerance:
            ambiguous += 1
        else:
            counts[names[order[0]]] += 1
    return dict(first_owner=dict(sorted(counts.items())), unblocked=unblocked, ambiguous=ambiguous,
                minimum_owner_gap_mm=min(gaps)*1000 if gaps else None)


def audit():
    blob = compare.camera.source_blob()
    target, uv, alpha, cutoff, factor = compare.surface(blob)
    parts = scene_parts(blob)
    name = compare.camera.mask.NAME
    world, _ = parts[name]
    if not (np.allclose(world.min(axis=0),target.min(axis=(0,1)),atol=1e-7,rtol=0)
            and np.allclose(world.max(axis=0),target.max(axis=(0,1)),atol=1e-7,rtol=0)):
        raise ValueError("Target coordinate frames disagree")
    views = {}
    grid = (np.arange(32)+.5)/32
    for view, axis in (("axial",1),("side",0)):
        axes = [i for i in range(3) if i != axis]
        projected = target[:,:,axes]
        lo, hi = projected.min(axis=(0,1)), projected.max(axis=(0,1))
        rays = np.array([lo+(hi-lo)*[x,y] for x in grid for y in grid])
        _, states = compare.camera.trace(target,uv,alpha,rays,cutoff,axis,factor,True)
        selected = rays[np.array([s=="through_mask" for s in states])]
        near, far = float(target[:,:,axis].min()-.1), float(target[:,:,axis].max()+.01)
        owners = {}
        if len(selected):
            for owner, (vertices, faces) in parts.items():
                if owner == name:
                    continue
                low, high = vertices.min(axis=0), vertices.max(axis=0)
                if (high[axis] <= near or low[axis] >= far or np.any(high[axes] < selected.min(axis=0))
                        or np.any(low[axes] > selected.max(axis=0))):
                    continue
                depths, _ = first_depths(vertices[faces], selected, axis, near, far)
                if np.isfinite(depths).any():
                    owners[owner] = depths
        views[view] = dict(through_target_mask=len(selected), **depth_order(owners,len(selected)))
    return dict(schema="daedalus.web_mask_depth_order.v1",
                source_sha256=hashlib.sha256(blob).hexdigest(), target=name, views=views,
                scope="Local orthographic rays and opaque static scene owners within the target depth window. "
                      "Nearest owner is not a rendered image or a WEB result. Ties within 1 nm remain ambiguous.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
