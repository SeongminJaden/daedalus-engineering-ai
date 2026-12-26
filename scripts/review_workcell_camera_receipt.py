"""Review a declared workcell return in fixed source-camera crops."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np

from scripts.audit_web_scene_raster import crop, projected, raster
from scripts.audit_web_target_raster import VIEWS_USED, pose_parts
from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.review_app_planned_receipt import review as planned_review
from scripts.review_workcell_motion_receipt import bind

GRID = (96, 64)
TIME = .5


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def measure(candidate, time=TIME):
    if type(time) not in (int, float) or not np.isfinite(time) or not 0 <= time <= 1:
        raise ValueError("Time outside clip")
    source, _ = build()
    result = dict(schema="daedalus.workcell_camera_return.v1", source_sha256=sha(source),
                  output_sha256=sha(candidate), grid=list(GRID), time_s=time, rows=[],
                  scope="Opaque triangle ownership at fixed crop cell centers. "
                        "Named root translations only; no rendered detection or physical result.")
    try:
        a, b = pose_parts(source, time), pose_parts(candidate, time)
        names = sorted(a.keys() | b.keys())
        labels = {name: i for i, name in enumerate(names)}
        rows = []
        for view in VIEWS_USED:
            pa, pb = projected(a, VIEWS[view]), projected(b, VIEWS[view])
            for target in TRACKS:
                if target not in pa or target not in pb:
                    rows.append(dict(view=view, target=target, status="unresolved_missing_target"))
                    continue
                bounds = crop({target: pa[target]})
                da, la = raster(pa, bounds, labels, GRID)
                db, lb = raster(pb, bounds, labels, GRID)
                am, bm = la == labels[target], lb == labels[target]
                paired = am & bm
                count = int(am.sum())
                errors = np.abs(da[paired] - db[paired]) * 1000
                rows.append(dict(view=view, target=target, status="sampled" if count else "unresolved_no_source_cells",
                    source_cells=count, output_cells=int(bm.sum()), retained_cells=int(paired.sum()),
                    lost_cells=int((am & ~bm).sum()), gained_cells=int((~am & bm).sum()),
                    retained_fraction=int(paired.sum()) / count if count else None,
                    max_paired_depth_error_mm=float(errors.max()) if len(errors) else None))
        result.update(status="measured", rows=rows)
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def review_web(receipt, candidate, time=TIME):
    if receipt.get("track") != "WEB":
        raise ValueError("WEB receipt required")
    bind(receipt, candidate)
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate, time))


def review_app(bundle, receipt, cloud_bytes, candidate, plan_as_of, time=TIME):
    result = dict(track="APP", status="review_required", blockers=[], measurement=None,
                  evidence_authenticity_verified=False, spending_authorized=False)
    if receipt.get("track") != "APP" or receipt.get("cloud_receipt_sha256") != sha(cloud_bytes):
        result["blockers"].append("track_or_cloud_hash_mismatch")
        return result
    try:
        cloud = json.loads(cloud_bytes)
        session = receipt.get("cloud_session_id")
        if not session or cloud.get("session_id") != session:
            result["blockers"].append("cloud_session_mismatch")
            return result
        planned = planned_review(bundle, session, cloud, plan_as_of)
        if planned["status"] != "declared_closed":
            result["blockers"].extend(planned["blockers"] or ["closure_unverified"])
            return result
        bind(receipt, candidate)
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        result["blockers"].append("invalid_or_mismatched_evidence")
        return result
    result.update(status="declared_bound", run_id=receipt["run_id"], measurement=measure(candidate, time))
    return result


def controls():
    source, frozen = build()
    def receipt(blob, run_id):
        return dict(schema="daedalus.workcell_motion_receipt.v1", track="WEB", status="completed",
                    source_sha256=sha(source), output_sha256=sha(blob), settings_sha256=sha(b"local control"),
                    run_id=run_id, build="synthetic")
    return dict(schema="daedalus.workcell_camera_controls.v1", synthetic=True,
                identity=review_web(receipt(source, "synthetic-identity"), source),
                frozen=review_web(receipt(frozen, "synthetic-frozen"), frozen))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    p.add_argument("--time", type=float, default=TIME, help="Clip time in seconds, from 0 to 1")
    args = p.parse_args()
    if not np.isfinite(args.time) or not 0 <= args.time <= 1:
        p.error("Time must be finite and within the clip")
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if not args.receipt:
        result = controls()
    else:
        receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle, args.cloud, args.plan_as_of)):
                p.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                                candidate, args.plan_as_of, args.time)
        else:
            result = review_web(receipt, candidate, args.time)
    print(json.dumps(result, indent=2, allow_nan=False))
