"""Compare the seating case on one shared camera ray grid."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import audit_web_bushing_bank_camera as bank
from scripts import audit_web_bushing_camera as camera
from scripts import prepare_web_bushing_seat_case as case

GRID = 21


def compare(source, supplied, eye, aim):
    a, b = bank.geometry(source), bank.geometry(supplied)
    name = case.BUSHING
    va, vb = a["parts"][name][0], b["parts"][name][0]
    ta, ba = bank.local(a, name, eye, va)
    tb, bb = bank.local(b, name, eye, vb)
    transitions, depths = {}, []
    # Both scenes use the union's projected bounds and identical rays.
    for ray, framed in camera.rays(np.concatenate((va, vb)), eye, aim, size=GRID):
        before, d0 = camera.classify(ta, ba, eye, ray, framed)
        after, d1 = camera.classify(tb, bb, eye, ray, framed)
        key = before+"_to_"+after
        transitions[key] = transitions.get(key, 0)+1
        if d0 is not None and d1 is not None:
            depths.append(abs(d0-d1)*1000)
    return dict(source_sha256=case.digest(source), supplied_sha256=case.digest(supplied), grid=GRID,
                transitions=transitions, paired_visible_rays=len(depths),
                max_paired_visible_depth_error_mm=max(depths) if depths else None)


def frame():
    scene = bank.geometry(case.source_bytes(case.SOURCE))
    v = scene["parts"][case.BUSHING][0]
    aim = (v.min(axis=0)+v.max(axis=0))/2
    return aim+np.asarray(camera.VIEWS["oblique"]), aim


def plan():
    eye, aim = frame()
    source, supplied = case.source_bytes(case.SOURCE), case.build()
    return dict(schema="daedalus.web_seat_shared_pixels.v1", view="oblique", eye_m=eye.tolist(),
                aim_m=aim.tolist(), image_px=[1280, 720], vertical_fov_deg=50,
                authored_control=compare(source, supplied, eye, aim), identity_control=compare(source, source, eye, aim),
                service_result=False,
                scope="Shared sparse opaque rays over the union of projected bounds. The authored shift is intentional. "
                      "No detector, calibrated camera or service output is measured.")


def review(receipt, supplied):
    bound = case.review(receipt, supplied)
    eye, aim = frame()
    return dict(schema="daedalus.web_seat_shared_pixel_review.v1", run_id=bound["run_id"],
                settings_sha256=bound["settings_sha256"], view="oblique", eye_m=eye.tolist(), aim_m=aim.tolist(),
                measurement=compare(case.build(), supplied, eye, aim), service_provenance_verified=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review", nargs=2, type=Path, metavar=("RECEIPT", "RETURNED"))
    args = p.parse_args()
    if args.review:
        receipt, returned = args.review
        if returned.stat().st_size > 256*1024*1024:
            p.error("Return exceeds local size limit")
        result = review(json.loads(receipt.read_bytes()), returned.read_bytes())
    else:
        result = plan()
    print(json.dumps(result, indent=2, allow_nan=False))
