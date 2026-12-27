"""Compare sampled tilted infinite-pin clearance on two synthetic beta scenes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts import check_workcell_tilted_gauge as gauge
from scripts import compare_web_seat_pin_fit as seat
from scripts import prepare_complex_workcell_motion as motion
from scripts.audit_workcell_motion_return_quality import check_static_bushings
from scripts.compare_complex_bore_return import load, mesh_at

POSES = ((0., 0.), (1., 0.), (1., 90.), (1., 180.), (1., 270.), (2., 0.), (2., 90.), (2., 180.), (2., 270.))


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def compare(source, returned, node, radius):
    a, b = mesh_at(load(source), node), mesh_at(load(returned), node)
    if a is None or b is None:
        raise ValueError("Missing registered bushing")
    if not all(m.is_watertight and m.is_winding_consistent for m in (a, b)):
        raise ValueError("Open or inconsistently wound bushing")
    origin = a.bounds.mean(axis=0)
    rows = []
    for tilt, azimuth in POSES:
        before = gauge.gauge(a.triangles, origin, tilt, azimuth, radius)
        after = gauge.gauge(b.triangles, origin, tilt, azimuth, radius)
        rows.append(dict(tilt_deg=tilt, azimuth_deg=azimuth, source=before, returned=after,
                         delta_um=after["clearance_um"]-before["clearance_um"],
                         sign_changed=(before["clearance_um"] > 0) != (after["clearance_um"] > 0)))
    return dict(schema="daedalus.beta_bushing_axis_tilt.v1", source_sha256=sha(source),
                output_sha256=sha(returned), node=node, origin_m=origin.tolist(), radius_m=radius,
                rows=rows, sign_changes=sum(r["sign_changed"] for r in rows),
                scope="Infinite rigid cylinder through the source midpoint, minimum distance to all "
                      "bushing triangles at sampled orientations. No finite insertion or contact result.")


def web_review(receipt, returned):
    source = seat.case.build()
    from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha
    if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "web"
            or receipt.get("status") != "completed" or valid_sha(receipt.get("input_sha256")) != sha(source)
            or valid_sha(receipt.get("output_sha256")) != sha(returned)
            or amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits"))):
        raise ValueError("WEB receipt mismatch")
    for key in ("run_id", "build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError("Missing receipt identity")
    valid_sha(receipt.get("settings_sha256"))
    amount(receipt.get("elapsed_seconds"))
    return dict(track="web", run_id=receipt["run_id"], evidence_authenticity_verified=False,
                measurement=compare(source, returned, seat.case.BUSHING, seat.PIN_RADIUS_M))


def app_review(bundle, receipt, cloud, returned, as_of):
    from scripts.review_app_motion_return import review
    bound = review(bundle, receipt, cloud, returned, as_of)
    if bound["status"] != "declared_bound":
        return dict(track="app", status="review_required", blockers=bound["blockers"], measurement=None)
    source, static = motion.build()
    if bound["motion_review"]["source_sha256"] != sha(source) or bound["motion_review"]["output_sha256"] != sha(returned):
        raise ValueError("APP motion identity mismatch")
    view = check_static_bushings(returned)
    return dict(track="app", status="declared_bound", evidence_authenticity_verified=False,
                run_id=bound["motion_review"]["run_id"], cloud_receipt_sha256=bound["cloud_receipt_sha256"],
                animated_source_sha256=sha(source), static_source_sha256=sha(static),
                measurement=compare(static, view, seat.case.BUSHING, .00998))


def controls():
    source = seat.case.build()
    animated, static = motion.build()
    from scripts.screen_complex_bushing_quantization import quantize
    rounded, _ = quantize(animated, 14)
    return dict(schema="daedalus.beta_bushing_axis_tilt_controls.v1", service_result=False,
                web_identity=compare(source, source, seat.case.BUSHING, seat.PIN_RADIUS_M),
                web_shifted=compare(source, seat.shifted_control(source), seat.case.BUSHING, seat.PIN_RADIUS_M),
                app_rounded=compare(static, check_static_bushings(rounded), seat.case.BUSHING, .00998),
                app_animated_sha256=sha(animated))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--web", nargs=2, type=Path, metavar=("RECEIPT", "RETURNED"))
    p.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURNED"))
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if args.web and args.app or args.app and not args.plan_as_of:
        p.error("Choose one track; APP requires --plan-as-of")
    if args.web:
        receipt, returned = args.web
        result = web_review(json.loads(receipt.read_bytes()), returned.read_bytes())
    elif args.app:
        bundle, receipt, cloud, returned = args.app
        result = app_review(json.loads(bundle.read_bytes()), json.loads(receipt.read_bytes()),
                            cloud.read_bytes(), returned.read_bytes(), args.plan_as_of)
    else:
        result = controls()
    print(json.dumps(result, indent=2, allow_nan=False))
