"""Select a fixed synthetic camera view for the authored WEB seating case."""
import json

import numpy as np

from scripts import audit_web_bushing_bank_camera as bank
from scripts import audit_web_bushing_camera as camera
from scripts import prepare_web_bushing_seat_case as case

WIDTH, HEIGHT, VFOV_DEG = 1280, 720, 50


def project(vertices, eye, aim):
    forward = aim-eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.])
    if np.linalg.norm(right) < 1e-12:
        raise ValueError("Camera direction parallel to up")
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    delta = vertices-eye
    depth = delta @ forward
    if not np.isfinite(depth).all() or np.any(depth <= 0):
        raise ValueError("Target crosses camera plane")
    scale = HEIGHT/(2*np.tan(np.deg2rad(VFOV_DEG)/2))
    return np.column_stack((WIDTH/2+scale*(delta @ right)/depth,
                            HEIGHT/2-scale*(delta @ up)/depth))


def visible(scene, name, vertices, eye, aim):
    target, blockers = bank.local(scene, name, eye, vertices)
    counts = {}
    for ray, framed in camera.rays(vertices, eye, aim):
        label, _ = camera.classify(target, blockers, eye, ray, framed)
        counts[label] = counts.get(label, 0)+1
    return counts


def audit():
    source, supplied = case.source_bytes(case.SOURCE), case.build()
    a, b = bank.geometry(source), bank.geometry(supplied)
    name = case.BUSHING
    va, vb = a["parts"][name][0], b["parts"][name][0]
    aim = (va.min(axis=0)+va.max(axis=0))/2
    rows = []
    for view, offset in camera.VIEWS.items():
        eye = aim+offset
        pa, pb = project(va, eye, aim), project(vb, eye, aim)
        center_a = (pa.min(axis=0)+pa.max(axis=0))/2
        center_b = (pb.min(axis=0)+pb.max(axis=0))/2
        before, after = visible(a, name, va, eye, aim), visible(b, name, vb, eye, aim)
        rows.append(dict(view=view, eye_m=eye.tolist(), aim_m=aim.tolist(), source_rays=before,
                         candidate_rays=after, projected_bbox_center_shift_px=float(np.linalg.norm(center_b-center_a))))
    # Prefer the view with the most visible samples in its less visible condition.
    ranked = sorted(rows, key=lambda r: (min(r["source_rays"].get("visible", 0),
                                             r["candidate_rays"].get("visible", 0)),
                                        r["projected_bbox_center_shift_px"]), reverse=True)
    best = ranked[0]
    selected = best["view"] if min(best["source_rays"].get("visible", 0),
                                    best["candidate_rays"].get("visible", 0)) > 0 else None
    return dict(schema="daedalus.web_bushing_seat_camera_plan.v1", source_sha256=case.digest(source),
                candidate_sha256=case.digest(supplied), image_px=[WIDTH, HEIGHT], vertical_fov_deg=VFOV_DEG,
                grid=camera.GRID, views=rows, selected_view=selected, service_result=False,
                scope="Synthetic fixed-view opaque ray samples and projected bounding-box displacement. "
                      "No detector, camera calibration, temporal visibility or WEB result is established.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
