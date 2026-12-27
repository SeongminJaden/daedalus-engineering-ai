"""Separate fixed-camera mesh changes from camera translation on synthetic workcells."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.audit_web_scene_raster import crop, raster, scene_parts
from scripts.audit_web_target_raster import pose_parts
from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.compare_web_bushing_seat_pixels import frame
from scripts.prepare_complex_workcell_motion import build, TRACKS
from scripts.prepare_web_bushing_seat_case import BUSHING
from scripts.project_complex_workcell_motion import project
from scripts.compare_web_seat_pin_fit import case, shifted_control

GRID = (48, 32)
OFFSETS_MM = (-1., 0., 1.)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def project_scene(parts, eye, aim, up):
    result = {}
    eye, aim = np.asarray(eye, dtype=float), np.asarray(aim, dtype=float)
    forward = aim-eye
    if (eye.shape != (3,) or aim.shape != (3,) or not np.isfinite(forward).all()
            or np.linalg.norm(forward) < 1e-12):
        raise ValueError("Invalid camera direction")
    forward = forward/np.linalg.norm(forward)
    near = .001
    for name, (vertices, faces) in parts.items():
        depth = (vertices-eye) @ forward
        front = depth >= near
        mask = front[faces].sum(axis=1)
        kept = faces[mask == 3]
        extra, triangles = [], []
        for face in faces[(mask > 0) & (mask < 3)]:
            polygon = []
            for i, j in zip(face, np.roll(face, -1)):
                if front[i]:
                    polygon.append(vertices[i])
                if front[i] != front[j]:
                    t = (near-depth[i])/(depth[j]-depth[i])
                    polygon.append(vertices[i]+t*(vertices[j]-vertices[i]))
            start = len(vertices)+len(extra)
            extra.extend(polygon)
            triangles.extend((start, start+k, start+k+1) for k in range(1, len(polygon)-1))
        if extra:
            vertices = np.vstack((vertices, extra))
            kept = np.vstack((kept, np.asarray(triangles, dtype=int)))
        if not len(kept):
            continue
        # Unreferenced vertices behind the near plane must not reach the projector.
        safe = vertices.copy()
        bad = (safe-eye) @ forward < near*.999
        safe[bad] = eye+forward*near
        pixels, z = project(safe, eye, aim, up)
        result[name] = (np.column_stack((pixels, z)), kept)
    return result


def compare_rasters(source_raster, candidate_raster, target_id):
    da, la = source_raster
    db, lb = candidate_raster
    a, b = la == target_id, lb == target_id
    paired = a & b
    return dict(source_cells=int(a.sum()), candidate_cells=int(b.sum()), retained=int(paired.sum()),
                lost=int((a & ~b).sum()), gained=int((~a & b).sum()),
                max_paired_depth_error_mm=float(np.abs(da[paired]-db[paired]).max()*1000)
                if paired.any() else None)


def measure(reference, supplied, target, eye, aim, up, offsets=OFFSETS_MM):
    if target not in reference or target not in supplied:
        raise ValueError("Missing target")
    if len(offsets) > 5 or not offsets or any(not np.isfinite(v) or abs(v) > 5 for v in offsets):
        raise ValueError("Invalid bounded camera offsets")
    labels = {name: i for i, name in enumerate(sorted(reference.keys() | supplied.keys()))}
    eye, aim, up = map(lambda x: np.asarray(x, dtype=float), (eye, aim, up))
    projected = project_scene(reference, eye, aim, up)
    bounds = crop({target: projected[target]})
    baseline = raster(projected, bounds, labels, GRID)
    forward = aim-eye
    right = np.cross(forward, up)
    if np.linalg.norm(right) < 1e-12:
        raise ValueError("Degenerate camera")
    right /= np.linalg.norm(right)
    rows = []
    for offset in offsets:
        delta = right*offset/1000
        # Translate eye and aim together to preserve orientation and intrinsics.
        shifted = project_scene(supplied, eye+delta, aim+delta, up)
        rows.append(dict(camera_right_offset_mm=offset,
                         **compare_rasters(baseline, raster(shifted, bounds, labels, GRID), labels[target])))
    return dict(target=target, grid=list(GRID), eye_m=eye.tolist(), aim_m=aim.tolist(), up=up.tolist(),
                source_crop_px=[v.tolist() for v in bounds], rows=rows)


def controls():
    source = case.build()
    eye, aim = frame()
    animated, _ = build()
    target = next(iter(TRACKS))
    motion_parts = pose_parts(animated, .5)
    return dict(schema="daedalus.beta_camera_extrinsics_controls.v1", service_result=False,
                web_source_sha256=sha(source), app_animated_sha256=sha(animated),
                web_identity=measure(scene_parts(source), scene_parts(source), BUSHING, eye, aim, [0,0,1]),
                web_shifted=measure(scene_parts(source), scene_parts(shifted_control(source)),
                                    BUSHING, eye, aim, [0,0,1]),
                app_identity=measure(motion_parts, motion_parts, target, VIEWS["original"],
                                     [.025,.78,0], [0,1,0]),
                scope="Fixed source crop and target ownership at grid centers. Camera-right translation "
                      "is a synthetic calibration error with fixed orientation and intrinsics. "
                      "APP uses the animated source at 0.5 s. No detector or service result is measured.")


def review_web(receipt, supplied):
    from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha
    if len(supplied) > 256 * 1024 * 1024:
        raise ValueError("Return exceeds local size limit")
    source = case.build()
    if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "web"
            or receipt.get("status") != "completed" or valid_sha(receipt.get("input_sha256")) != sha(source)
            or valid_sha(receipt.get("output_sha256")) != sha(supplied)
            or amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits"))):
        raise ValueError("WEB receipt mismatch")
    for key in ("run_id", "build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError("Missing receipt identity")
    valid_sha(receipt.get("settings_sha256"))
    amount(receipt.get("elapsed_seconds"))
    eye, aim = frame()
    return dict(track="web", run_id=receipt["run_id"], source_sha256=sha(source), output_sha256=sha(supplied),
                evidence_authenticity_verified=False,
                measurement=measure(scene_parts(source), scene_parts(supplied), BUSHING, eye, aim, [0,0,1]))


def review_app(bundle, receipt, cloud, supplied, as_of):
    from scripts.review_app_motion_return import review
    if len(supplied) > 256 * 1024 * 1024:
        raise ValueError("Return exceeds local size limit")
    bound = review(bundle, receipt, cloud, supplied, as_of)
    if bound["status"] != "declared_bound":
        return dict(track="app", status="review_required", blockers=bound["blockers"], measurement=None)
    source, _ = build()
    if bound["motion_review"]["source_sha256"] != sha(source) or bound["motion_review"]["output_sha256"] != sha(supplied):
        raise ValueError("APP motion identity mismatch")
    target = next(iter(TRACKS))
    return dict(track="app", status="declared_bound", run_id=bound["motion_review"]["run_id"],
                cloud_receipt_sha256=bound["cloud_receipt_sha256"], evidence_authenticity_verified=False,
                source_sha256=sha(source), output_sha256=sha(supplied),
                measurement=measure(pose_parts(source,.5), pose_parts(supplied,.5), target,
                                    VIEWS["original"], [.025,.78,0], [0,1,0]))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--web", nargs=2, type=Path)
    p.add_argument("--app", nargs=4, type=Path)
    p.add_argument("--plan-as-of")
    a=p.parse_args()
    if a.web and a.app or a.app and not a.plan_as_of:
        p.error("Choose one track; APP requires --plan-as-of")
    if (a.web or a.app) and (a.web or a.app)[-1].stat().st_size > 256 * 1024 * 1024:
        p.error("Return exceeds local size limit")
    if a.web:
        r,s=a.web
        result=review_web(json.loads(r.read_bytes()),s.read_bytes())
    elif a.app:
        b,r,c,s=a.app
        result=review_app(json.loads(b.read_bytes()),json.loads(r.read_bytes()),c.read_bytes(),s.read_bytes(),a.plan_as_of)
    else:
        result=controls()
    print(json.dumps(result,indent=2,allow_nan=False))
