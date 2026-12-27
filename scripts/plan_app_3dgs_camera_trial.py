"""Preflight an authored 3DGS camera control without launching APP."""
import hashlib
import json

import numpy as np

from scripts import audit_3dgs_editor_return as ply
from scripts import prepare_web_3dgs_fixture as fixture
from scripts import screen_3dgs_camera_calibration as camera


def plan(include_observability=False, include_stereo=False):
    source = fixture.encode()
    if hashlib.sha256(source).hexdigest() != ply.SOURCE_SHA:
        raise ValueError("Changed synthetic source")
    fields = ply.parse_ply(source)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
    rig = camera.RIG
    views = []
    for c in rig["cameras"]:
        local, pixels = camera.project_points(xyz, c, rig)
        inside = ((pixels[:, 0] >= 0) & (pixels[:, 0] < rig["width"])
                  & (pixels[:, 1] >= 0) & (pixels[:, 1] < rig["height"]))
        views.append(dict(name=c["name"], in_frame_centers=int(inside.sum()),
                          min_depth_m=float(local[:, 2].min())))
    rig_bytes = json.dumps(rig, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    result = dict(schema="daedalus.app_3dgs_camera_plan.v1", track="APP",
                source_sha256=ply.SOURCE_SHA, source_bytes=len(source), splats=len(xyz),
                rig_sha256=hashlib.sha256(rig_bytes).hexdigest(), rig_schema=rig["schema"], views=views,
                blockers=["host_approval_unverified", "cloud_authorization_unverified",
                          "app_history_unverified", "camera_file_format_unverified",
                          "no_capture_camera_provenance", "billing_and_quote_unverified"],
                execution_verified=False, spending_authorized=False,
                scope="Synthetic source and local pinhole rig only. This rig is not a verified "
                      "AeroPyle camera file. No capture, APP result or cloud resource is used.")

    if include_observability:
        from scripts import screen_3dgs_camera_observability as observability
        measured = observability.audit()
        if measured["source_sha256"] != result["source_sha256"]:
            raise ValueError("Camera observability source mismatch")
        result["observability"] = dict(parameters=measured["parameters"],
                                       parameter_scales=measured["parameter_scales"],
                                       views=measured["views"],
                                       scope=measured["scope"])
    if include_stereo:
        from scripts import screen_3dgs_stereo_registration as stereo
        measured = stereo.audit()
        if measured["source_sha256"] != result["source_sha256"]:
            raise ValueError("Stereo source mismatch")
        result["stereo_control"] = dict(perturbation_world_m=measured["perturbation_world_m"],
                                        results=measured["results"], scope=measured["scope"])
    return result



if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observability", action="store_true")
    parser.add_argument("--stereo", action="store_true")
    args = parser.parse_args()
    print(json.dumps(plan(args.observability, args.stereo), indent=2, allow_nan=False))
