"""Compare gate occlusion on a receipt-bound local GLB return."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np

from scripts import review_workcell_gate_return as gate
from scripts.study_gate_camera_occlusion import EYES, GRID, TIMES, sample
from scripts.prepare_workcell_gate_transfer import build

BOUNDS_SCREEN_MM = .1


def measure(candidate):
    source = gate.source_blob()
    result = dict(schema="daedalus.gate_camera_return.v1", source_sha256=gate.sha(source),
                  output_sha256=gate.sha(candidate), bounds_screen_mm=BOUNDS_SCREEN_MM,
                  scope="Gate oriented bounds only, fixed eyes and sampled pallet face cells. "
                        "Matching bounds do not establish matching mesh surfaces or rendered visibility.")
    try:
        ref, actual = gate.read_scene(source), gate.read_scene(candidate)
        error = max(float(np.max(np.abs(ref[n]["bounds"] - actual[n]["bounds"]))) * 1000 for n in gate.NAMES)
        result["max_local_bounds_error_mm"] = error
        if error > BOUNDS_SCREEN_MM:
            raise ValueError("Local bounds changed beyond screening tolerance")
        rows = []
        for view, eye in EYES.items():
            for time in TIMES:
                a, b = sample(ref, time, eye), sample(actual, time, eye)
                rows.append(dict(view=view, time_s=time, source_occluded=sum(a), output_occluded=sum(b),
                                 newly_occluded=sum(not x and y for x,y in zip(a,b,strict=True)),
                                 newly_visible=sum(x and not y for x,y in zip(a,b,strict=True))))
        result.update(status="measured", grid=list(GRID), eyes_m=EYES, rows=rows)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def review_web(receipt, candidate):
    gate.bind(receipt, candidate, "WEB")
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate))


def review_app(bundle, receipt, cloud, candidate, plan_as_of):
    # The gate reviewer verifies declared closure and receipt bindings before measurement.
    result = gate.review_app(bundle, receipt, cloud, candidate, plan_as_of)
    if result["status"] == "declared_bound":
        result["measurement"] = measure(candidate)
    return result


def controls():
    return dict(schema="daedalus.gate_camera_controls.v1", synthetic=True,
                identity=measure(build("synchronized")), delayed=measure(build("late")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--cloud", type=Path)
    parser.add_argument("--plan-as-of")
    args = parser.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        parser.error("Provide both receipt and candidate")
    if not args.receipt:
        result = controls()
    else:
        receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle, args.cloud, args.plan_as_of)):
                parser.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                                candidate, args.plan_as_of)
        else:
            result = review_web(receipt, candidate)
    print(json.dumps(result, indent=2, allow_nan=False))
