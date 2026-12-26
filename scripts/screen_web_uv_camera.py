"""Rasterize one synthetic bushing to measure seam visibility from fixed views."""
import json

import numpy as np

from scripts import audit_web_uv_seams as seams
from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_texture_encoding as images
from scripts import screen_web_uv_weld as weld

SIZE = 128
VIEWS = ((1., 0., 0.), (1., .4, .6), (-1., .2, 0.))


def render(triangles, uv, image, direction, size=SIZE, frame=None):
    p = np.asarray(triangles, float)
    direction = np.asarray(direction, float)
    if size < 4 or p.ndim != 3 or p.shape[1:] != (3, 3) or uv.shape != p.shape[:2]+(2,):
        raise ValueError("Invalid raster inputs")
    if not np.isfinite(direction).all() or np.linalg.norm(direction) < 1e-9:
        raise ValueError("Invalid view direction")
    d = direction/np.linalg.norm(direction)
    up = np.array([0., 1., 0.])
    if abs(d@up) > .99:
        up = np.array([0., 0., 1.])
    right = np.cross(up, d)
    right /= np.linalg.norm(right)
    vertical = np.cross(d, right)
    reference = p if frame is None else np.asarray(frame, float)
    center = (reference.min(axis=(0, 1))+reference.max(axis=(0, 1)))/2
    q = p-center
    xy = np.stack((q@right, -(q@vertical)), axis=-1)
    ref_xy = np.stack(((reference-center)@right, -((reference-center)@vertical)), axis=-1)
    extent = np.max(np.abs(ref_xy))
    if extent < 1e-12:
        raise ValueError("Degenerate projection")
    xy = xy/extent*(size*.45)+(size-1)/2
    depth = q@d
    zbuf = np.full((size, size), -np.inf)
    rgb = np.zeros((size, size, 3))
    for xy3, z3, uv3 in zip(xy, depth, uv):
        lo = np.maximum(0, np.ceil(xy3.min(axis=0)).astype(int))
        hi = np.minimum(size-1, np.floor(xy3.max(axis=0)).astype(int))
        if np.any(lo > hi):
            continue
        a, b, c = xy3
        basis = np.column_stack((b-a, c-a))
        if abs(np.linalg.det(basis)) < 1e-10:
            continue
        yy, xx = np.mgrid[lo[1]:hi[1]+1, lo[0]:hi[0]+1]
        coords = np.stack((xx, yy), axis=-1)
        bc = (coords-a)@np.linalg.inv(basis).T
        weights = np.concatenate((1-bc.sum(axis=-1, keepdims=True), bc), axis=-1)
        z = weights@z3
        valid = (weights >= -1e-9).all(axis=-1) & (z > zbuf[yy, xx]+1e-10)
        if valid.any():
            iy, ix = yy[valid], xx[valid]
            zbuf[iy, ix] = z[valid]
            rgb[iy, ix] = seams.sample(image, weights[valid]@uv3)
    return rgb, np.isfinite(zbuf)


def audit():
    source, manifest = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    bad, _ = weld.weld(base, "position")
    good, _ = weld.weld(base, "position_uv")
    name = bank.bank.NAMES[0]

    def view_data(blob):
        doc, data = seams.parse(blob)
        p, uv, _ = seams.node_arrays(doc, data, name)
        return p, uv, images.image_at(blob)

    p, uv, image = view_data(base)
    rows = []
    for label, blob in (("attribute_aware", good), ("position_only", bad)):
        cp, cuv, ci = view_data(blob)
        if not np.array_equal(p, cp):
            raise ValueError("Triangle correspondence changed")
        for direction in VIEWS:
            a, ma = render(p, uv, image, direction)
            b, mb = render(cp, cuv, ci, direction)
            if not np.array_equal(ma, mb) or not ma.any():
                raise ValueError("Visibility changed or target absent")
            error = np.abs(a[ma]-b[ma]).mean(axis=1)
            rows.append(dict(mode=label, direction=list(direction), visible_pixels=int(ma.sum()),
                             mean_rgb_error=float(error.mean()), max_rgb_error=float(error.max()),
                             changed_pixels=int((error > 1e-6).sum())))
    return dict(schema="daedalus.web_uv_camera.v1", source_sha256=manifest["glb_sha256"],
                node=name, size=SIZE, rows=rows,
                scope="Orthographic, unlit bilinear texture rasterization of one isolated synthetic "
                      "bushing. No external occluders, shading, renderer or WEB output are assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
