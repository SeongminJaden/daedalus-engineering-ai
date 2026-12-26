"""Compare bounded synthetic camera layouts under a displaced gripper jaw."""
import json
from itertools import product

import numpy as np

from scripts import audit_app_stereo_gripper_visibility as visibility
from scripts import screen_app_stereo_gripper_pose as pose
from scripts import screen_app_stereo_baselines as stereo

# Offsets from the workpiece center, in metres. The third camera is held out.
LAYOUTS = {
    "front": ((-.25, -.6, .5), (.25, -.6, .5), (0., -.7, .4)),
    "rear": ((-.25, .6, .5), (.25, .6, .5), (0., .7, .4)),
    "elevated": ((-.25, -.15, .8), (.25, -.15, .8), (0., .2, .8)),
}
MIN_LANDMARKS = 6
ROTATION_LIMIT_DEG = .1


def cameras(offsets):
    cams = []
    for offset in offsets:
        cam = stereo.camera.camera(visibility.CENTER + offset, visibility.CENTER)
        k = np.asarray(cam["K"], float)
        k[0, :] *= visibility.RESOLUTION[0]/1280
        k[1, :] *= visibility.RESOLUTION[1]/720
        cam["K"] = k.tolist()
        cams.append(cam)
    return cams


def evaluate(blob, cams):
    blockers, workpiece = visibility.geometry(blob)
    eyes = [-np.asarray(c["R"]).T @ np.asarray(c["t"]) for c in cams]
    points = []
    for target in visibility.targets():
        if target["face"] != "top":
            continue
        if all(visibility.classify(target["point"], eye, blockers, workpiece) == "visible"
               for eye in eyes):
            points.append(target["point"])
    points = np.asarray(points)
    result = dict(gripper_sha256=visibility.gripper.choose.aperture.digest(blob),
                  landmark_count=len(points), status="unresolved")
    if len(points) < 3:
        return result
    pixels = [[stereo.camera.project(c, p) for c in cams] for p in points]
    errors = []
    try:
        for signs in product((-1., 1.), repeat=4):
            offsets = np.array(signs).reshape(2, 2)*stereo.PIXEL_ERROR
            reconstructed = np.array([stereo.camera.triangulate(cams[:2], np.array(uv[:2])+offsets)
                                      for uv in pixels])
            rotation, translation = pose.rigid_fit(points, reconstructed)
            center = rotation @ visibility.CENTER + translation
            angle = np.degrees(np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1)))
            heldout = max(np.linalg.norm(stereo.camera.project(cams[2], rotation @ p+translation)-uv[2])
                          for p, uv in zip(points, pixels, strict=True))
            errors.append(dict(center_mm=float(np.linalg.norm(center-visibility.CENTER)*1000),
                               rotation_deg=float(angle), heldout_px=float(heldout)))
    except ValueError as exc:
        return dict(result, reason=str(exc))
    return dict(result, status="measured", trials=len(errors),
                max_center_mm=max(e["center_mm"] for e in errors),
                max_rotation_deg=max(e["rotation_deg"] for e in errors),
                max_heldout_px=max(e["heldout_px"] for e in errors))


def audit():
    source = visibility.gripper.reference()
    states = dict(nominal=source, lifted=visibility.lifted_jaw(source))
    rows = []
    for name, offsets in LAYOUTS.items():
        cams = cameras(offsets)
        measurements = {state: evaluate(blob, cams) for state, blob in states.items()}
        passes = all(r["status"] == "measured" and r["landmark_count"] >= MIN_LANDMARKS
                     and r["max_center_mm"] <= stereo.POSITION_LIMIT_MM
                     and r["max_rotation_deg"] <= ROTATION_LIMIT_DEG for r in measurements.values())
        rows.append(dict(layout=name, offsets_m=[list(v) for v in offsets], states=measurements, passes=passes))
    eligible = [r for r in rows if r["passes"]]
    best = min(eligible, key=lambda r: max(s["max_center_mm"] for s in r["states"].values())) if eligible else None
    return dict(schema="daedalus.app_occlusion_stereo_plan.v1", resolution=list(visibility.RESOLUTION),
                pixel_error=stereo.PIXEL_ERROR, min_landmarks=MIN_LANDMARKS,
                position_limit_mm=stereo.POSITION_LIMIT_MM, rotation_limit_deg=ROTATION_LIMIT_DEG,
                layouts=rows, selected_layout=best["layout"] if best else None,
                scope="Synthetic opaque geometry, shared signed pixel offsets and rigid fits. "
                      "No detector, calibration measurement or APP run is established.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
