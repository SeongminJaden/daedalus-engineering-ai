"""Measure the rotational ambiguity of the synthetic hex-head camera target."""
import io
import json

import numpy as np
import trimesh

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_web_threaded_fixture import STATIONS, build, digest
from scripts.project_complex_workcell_motion import project


def audit():
    blob = build()
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    transform, geom = scene.graph["thread-head-0"]
    head = scene.geometry[geom].copy().apply_transform(transform)
    x,z = STATIONS[0]
    center = np.array([x,.75+.009+.0015,z])
    rotate = trimesh.transformations.rotation_matrix(np.pi/3,[0,1,0],point=center)
    rotated = head.copy().apply_transform(rotate)
    # Keep the head center fixed to isolate its sixty-degree geometric symmetry.
    views = {"top": (center+[0,.08,0], [0,0,1]),
             "oblique": (center+[.045,.065,.035], [0,1,0])}
    rows = []
    for name,(eye,up) in views.items():
        pixels, _ = project(np.vstack((head.vertices,rotated.vertices)),eye,center,up)
        forward = center-eye
        forward /= np.linalg.norm(forward)
        right = np.cross(forward,up)
        right /= np.linalg.norm(right)
        vertical = np.cross(right,forward)
        focal = 720/(2*np.tan(np.deg2rad(50)/2))
        lo, hi = pixels.min(axis=0), pixels.max(axis=0)
        changed, paired, worst = 0, 0, 0.
        for y in lo[1]+(np.arange(31)+.61)*(hi[1]-lo[1])/31:
            for xpx in lo[0]+(np.arange(31)+.37)*(hi[0]-lo[0])/31:
                ray = forward+(xpx-640)/focal*right-(y-360)/focal*vertical
                ray /= np.linalg.norm(ray)
                a, b = first_hit(head.triangles,eye,ray), first_hit(rotated.triangles,eye,ray)
                changed += int(np.isfinite(a) != np.isfinite(b))
                if np.isfinite(a) and np.isfinite(b):
                    paired += 1
                    worst = max(worst,abs(a-b))
        # An authored point on one vertex illustrates an asymmetric fiducial.
        marker = center + [.008,.0015,0]
        moved = (rotate @ np.r_[marker,1])[:3]
        image,_ = project([marker,moved],eye,center,up)
        rows.append(dict(view=name,rays=31**2,paired_hits=paired,changed_hit_mask=changed,
                         max_paired_depth_difference_m=round(float(worst),12),
                         hypothetical_marker_shift_px=round(float(np.linalg.norm(image[1]-image[0])),6)))
    return dict(schema="daedalus.web_fastener_pose.v1",source_sha256=digest(blob),rotation_degrees=60,
                rows=rows,scope="Head-only opaque triangle rays with center fixed. An unrendered "
                                     "asymmetric point illustrates a possible fiducial. Scene occlusion, "
                                     "lighting, texture and detector performance remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
