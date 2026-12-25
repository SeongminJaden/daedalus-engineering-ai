"""Estimate a shared camera-frame translation using disjoint metric anchors."""
import json

import numpy as np

from scripts.audit_app_camera_calibration import camera, digest, project, shift_world_frame, triangulate


def align_translation(reconstructed, reference):
    a, b = np.asarray(reconstructed, float), np.asarray(reference, float)
    if a.ndim != 2 or a.shape != b.shape or a.shape[1] != 3 or not len(a):
        raise ValueError("Expected matched nonempty 3D anchors")
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Expected finite anchors")
    return np.mean(b-a, axis=0)


def audit():
    anchors = [[x, y, 0.] for x in (-.05, .05) for y in (-.03, .03)]
    heldout = [[x, y, z] for x in (-.03, .03) for y in (-.02, .02) for z in (.01, .025)]
    cams = [camera(c, [0., 0., .01]) for c in ((-.25, -.6, .5), (.25, -.6, .5), (0., -.7, .4))]
    shifted = shift_world_frame(cams, [.01, 0., 0.])
    def reconstruct(points):
        return [triangulate(shifted[:2], [project(c, p) for c in cams[:2]]) for p in points]
    rebuilt_anchors, rebuilt_test = reconstruct(anchors), reconstruct(heldout)
    correction = align_translation(rebuilt_anchors, anchors)
    def max_error(points):
        return max(float(np.linalg.norm(a-b)*1000) for a,b in zip(points, heldout, strict=True))
    return dict(schema="daedalus.app_metric_anchor_control.v1",
                source_sha256=digest(dict(anchors_m=anchors, heldout_m=heldout, cameras=cams)),
                calibration_sha256=digest(shifted), anchor_count=len(anchors), heldout_count=len(heldout),
                correction_mm=(correction*1000).tolist(), uncorrected_max_mm=max_error(rebuilt_test),
                corrected_max_mm=max_error([p+correction for p in rebuilt_test]),
                scope="Synthetic translation-only correction fitted on separate known anchors. "
                      "No rotation, noisy measurements or APP execution is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
