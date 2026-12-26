"""Compare image sizes and stereo baselines for a synthetic gripper inspection."""
import json
from itertools import product

from scripts import screen_app_stereo_baselines as stereo

RESOLUTIONS = ((640, 360), (1280, 720), (2560, 1440))


def audit():
    rows = []
    for resolution, baseline in product(RESOLUTIONS, stereo.BASELINES_M):
        cams = stereo.resized_cameras(baseline, resolution)
        width, height = resolution
        in_frame = all(stereo.PIXEL_ERROR <= u < width-stereo.PIXEL_ERROR
                       and stereo.PIXEL_ERROR <= v < height-stereo.PIXEL_ERROR
                       for c in cams for p in stereo.POINTS for u, v in [stereo.camera.project(c, p)])
        result = stereo.evaluate(baseline, resolution=resolution)
        rows.append(dict(resolution=list(resolution), baseline_m=baseline,
                         pixels_per_view=width*height, all_points_in_frame=in_frame,
                         max_position_error_mm=result["max_position_error_mm"],
                         max_heldout_reprojection_px=result["max_heldout_reprojection_px"],
                         within_position_limit=result["within_position_limit"],
                         trials=result["trials"], eligible=in_frame and result["all_within_limit"]))
    feasible = [r for r in rows if r["eligible"]]
    selected = min(feasible, key=lambda r: (r["pixels_per_view"], r["baseline_m"])) if feasible else None
    return dict(schema="daedalus.app_stereo_capture_plan.v1",
                position_limit_mm=stereo.POSITION_LIMIT_MM, pixel_error=stereo.PIXEL_ERROR,
                rows=rows, selected=selected,
                scope="Synthetic fixed-FOV pinhole cameras with constant pixel noise and a held-out "
                      "third view. Pixel count is a storage proxy. Occlusion, optics, calibration "
                      "and APP execution remain unmeasured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
