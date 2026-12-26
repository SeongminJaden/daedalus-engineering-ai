"""Measure idealized projected tag contrast at three fixed camera distances."""
import json

import numpy as np

from scripts import sample_gate_tag_surface as surface
from scripts import review_gate_label_texture as texture

FOCAL_PX = 800
DISTANCES_M = (.8, 1.6, 3.2)
SUPERSAMPLE = 4


def image(mesh, distance, reference):
    if distance not in DISTANCES_M:
        raise ValueError("Distance outside registered camera study")
    # Registration is always based on the pinned reference, not candidate bounds.
    ref = reference[0]
    low, high = ref.min(axis=0), ref.max(axis=0)
    width, height = [max(1, round((high[i]-low[i])*FOCAL_PX/distance)) for i in (0,2)]
    if max(width, height) > 100:
        raise ValueError("Projected tag exceeds study limit")
    w, h = width*SUPERSAMPLE, height*SUPERSAMPLE
    u,v = np.meshgrid((np.arange(w)+.5)/w, (np.arange(h)+.5)/h)
    points = np.column_stack((low[0]+u.ravel()*(high[0]-low[0]), np.full(w*h, ref[0,1]),
                              low[2]+v.ravel()*(high[2]-low[2])))
    covered, colors = surface.sample(mesh, points)
    rgb = colors.reshape(height,SUPERSAMPLE,width,SUPERSAMPLE,3).mean(axis=(1,3))
    coverage = covered.reshape(height,SUPERSAMPLE,width,SUPERSAMPLE).mean(axis=(1,3))
    return rgb, coverage


def contrast(rgb):
    luminance = rgb @ np.array([.2126,.7152,.0722])
    return float(luminance.std())


def measure(candidate):
    source = surface.gate.source_blob()
    ref, actual = surface.geometry(source), surface.geometry(candidate)
    rows = []
    for distance in DISTANCES_M:
        a, ac = image(ref,distance,ref)
        b, bc = image(actual,distance,ref)
        error = np.abs(a-b).mean(axis=2)
        rows.append(dict(distance_m=distance, pixels=[a.shape[1],a.shape[0]],
                         source_luminance_std=contrast(a), output_luminance_std=contrast(b),
                         mean_rgb_error=float(error.mean()), max_pixel_mae=float(error.max()),
                         changed_pixels_over_12=int((error > 12).sum()),
                         minimum_coverage=float(bc.min()), source_minimum_coverage=float(ac.min())))
    return dict(schema="daedalus.gate_tag_camera.v1", source_sha256=surface.gate.sha(source),
                output_sha256=surface.gate.sha(candidate), focal_px=FOCAL_PX, supersample=SUPERSAMPLE,
                rows=rows, scope="Ideal fronto-parallel pinhole, base-color encoded RGB and box averaging. "
                "No lens blur, noise, lighting, detector, scene occlusion or rendered service output.")


def controls():
    return dict(schema="daedalus.gate_tag_camera_controls.v1", synthetic=True,
                identity=measure(surface.gate.source_blob()), subdivided=measure(surface.subdivided_control()),
                blank=measure(texture.blank_control()), shifted_uv=measure(texture.shifted_uv_control()))


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
