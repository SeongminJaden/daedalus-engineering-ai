"""Compare an unclassified GLB against the same 289 sites of the source and WEB job 388."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.evaluate_app_surface import error_metrics, sample_residuals

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
ARCHIVE = ROOT / "surface-388-probes-v1.json"


def baseline(source, returned):
    record = json.loads((ROOT / "surface-web-388.json").read_bytes())
    result = dict(schema="daedalus.surface_388.v1", grid="17x17 x-major offsets 0.37,0.61")
    for key, blob in (("source", source), ("returned", returned)):
        digest = sha256(blob).hexdigest()
        if digest != record[key]["sha256"]:
            raise ValueError(f"Incorrect job 388 {key} digest")
        values, missing, ambiguous = sample_residuals(blob)
        if missing or ambiguous or len(values) != 289 or not np.isfinite(values).all():
            raise ValueError("Incomplete reference")
        result[key] = dict(sha256=digest, residual_mm=values.tolist())
    delta = np.array(result["returned"]["residual_mm"]) - result["source"]["residual_mm"]
    metrics = error_metrics(delta)
    for key, value in metrics.items():
        if not np.isclose(value, record["returned"]["source_comparison"][key], atol=1e-10, rtol=0):
            raise ValueError("Archived displacement mismatch")
    result["web_minus_source"] = dict(**metrics, positive=int(sum(delta > 0)),
                                      negative=int(sum(delta < 0)), mean_mm=float(delta.mean()))
    return result


def compare(reference, values, missing, ambiguous):
    src = np.array(reference["source"]["residual_mm"])
    web = np.array(reference["returned"]["residual_mm"])
    if values.shape != (289,) or src.shape != values.shape or web.shape != values.shape:
        raise ValueError("Expected the fixed 17 by 17 grid")
    valid = np.isfinite(values)
    if missing + ambiguous != int(sum(~valid)):
        raise ValueError("Probe coverage mismatch")
    result = dict(paired=int(sum(valid)), missing=missing, ambiguous=ambiguous,
                  candidate_minus_source=error_metrics(values-src), candidate_minus_web=error_metrics(values-web))
    if valid.all():
        change = np.abs(values-src) - np.abs(web-src)
        result["absolute_error_change"] = dict(smaller=int(sum(change < -1e-9)),
                                               larger=int(sum(change > 1e-9)),
                                               tied=int(sum(np.abs(change) <= 1e-9)))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--archive", type=Path, nargs=2, metavar=("SOURCE", "WEB"))
    mode.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    if args.archive:
        report = baseline(*(p.read_bytes() for p in args.archive))
    else:
        blob = args.candidate.read_bytes()
        raw = ARCHIVE.read_bytes()
        report = dict(candidate_sha256=sha256(blob).hexdigest(), reference_sha256=sha256(raw).hexdigest(),
                      **compare(json.loads(raw), *sample_residuals(blob)))
    print(json.dumps(report, indent=2, allow_nan=False))
