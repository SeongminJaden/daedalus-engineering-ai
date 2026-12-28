"""Separate the payload, dark border and white margin of the guarded source."""
import json

import numpy as np

from scripts import tag_turn_guard_view as view


def regions():
    grid = np.indices((10, 10))[::-1].reshape(2, -1)
    depth = np.minimum(grid, 9-grid).min(axis=0)
    return (grid+.5)/10, dict(payload=depth>=2, border=depth==1, margin=depth==0)


def coverage(blob, base, offset, uv):
    camera = view.camera_at(base, offset)
    targets = view.visibility.probe_targets(blob, camera, uv)
    points = targets.reshape(-1, 3)
    xy, _ = view.payload.tag.project(points, **camera)
    inside = np.all((xy>=0)&(xy<[camera["width"],camera["height"]]),axis=1)
    guard = view.guard.guard(np.asarray(base["target"]),70)
    hidden = view.visibility.blocked(np.asarray(camera["eye"]), points, guard)
    blocked, _, _ = view.visibility.workcell_mask(blob, camera, targets)
    return (inside & ~hidden).reshape(blocked.shape) & ~blocked


def report():
    blob, camera, pixels = view.payload.inputs()
    uv, groups = regions()
    x,y = (uv*160).astype(int)
    if np.any(pixels[y,x][groups["border"]]!=0) or np.any(pixels[y,x][groups["margin"]]!=255):
        raise ValueError("Unexpected tag border")
    left, right = [coverage(blob, camera, dx, uv) for dx in (-.4,.4)]
    views = {}
    for name, visible in (("minus_x",left),("plus_x",right),("union",left|right)):
        views[name] = {k:visible[:,mask].sum(axis=1).tolist() for k,mask in groups.items()}
    return dict(schema="daedalus.tag_border.v1",source_sha256=view.payload.tag.sha(blob),
                times_s=view.payload.audit.channel.TIMES.tolist(), offsets_m=[-.4,.4],
                region_sizes={k:int(mask.sum()) for k,mask in groups.items()},views=views,
                scope="Synthetic 70 mm guard. Cell-center visibility in matched source views. "
                      "Union assumes known cell correspondence. No image fusion or tag decoding.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
