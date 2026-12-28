"""Conservative lateral mounting window for the overhead payload probes."""
import json
import math

import numpy as np

from scripts import tag_turn_guard_view as view


def window(leftmost, half_pixel, half_frame, guard_half_width, height_fraction):
    if not 0 < height_fraction < 1 or min(half_pixel, half_frame, guard_half_width) <= 0:
        raise ValueError("Invalid camera or guard dimensions")
    left = leftmost-half_pixel
    low = (guard_half_width-(1-height_fraction)*left)/height_fraction
    high = half_frame+left
    return [low, high] if low < high else None


def report():
    blob, base, pixels = view.payload.inputs()
    center = np.asarray(base["target"])
    height = base["eye"][1]-center[1]
    scale = 2*height*math.tan(math.radians(base["vfov_deg"])/2)/base["height"]
    a,b,c = [view.payload.audit.trajectory(blob,u) for u in ((0,1),(1,1),(0,0))]
    uv = (np.indices((6,6))[::-1].reshape(2,-1)+2.5)/10
    points = a[:,None,:]+(np.stack((b-a,c-a),axis=2)@uv).transpose(0,2,1)-center
    if (not np.allclose(points[:,:,1],0,atol=1e-10) or
            np.max(np.abs(points[:,:,[0,2]]))+scale/2 >= min(base["height"],base["width"])*scale/2):
        raise ValueError("Expected an in-frame parallel plate")
    bounds = window(float(points[:,:,0].min()),scale/2,base["width"]*scale/2,.035,.1/height)
    if bounds is None:
        raise ValueError("No guaranteed lateral window")
    midpoint = sum(bounds)/2
    offsets = [bounds[0]-.005, bounds[0]+.001, midpoint, bounds[1]-.001, bounds[1]+.005]
    checks = []
    for dx in offsets:
        result = view.assess(blob, base, view.camera_at(base, dx), pixels)
        checks.append(dict(dx_m=dx, visible=sum(result["visible"]), outside=result["outside_frame"],
                           eligible=result["eligible"]))
    return dict(schema="daedalus.tag_mount.v1",source_sha256=view.payload.tag.sha(blob),
                half_pixel_m=scale/2,open_window_m=bounds,midpoint_m=midpoint,
                half_width_m=(bounds[1]-bounds[0])/2,checks=checks,
                scope="Sufficient guard and frame bounds at nine source times with half-pixel uncertainty. "
                      "Other mesh occlusion and payload correctness checked only at the listed offsets.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
