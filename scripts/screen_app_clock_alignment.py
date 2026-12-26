"""Bound sampled GPU observations under an affine clock alignment model."""
import argparse
import json
from pathlib import Path
import re

from scripts.summarize_app_gpu_samples import number


def review(record):
    if record.get("schema") != "daedalus.app_clock_alignment.v1":
        raise ValueError("Unsupported clock record")
    if not isinstance(record.get("source_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", record["source_sha256"]):
        raise ValueError("Invalid source digest")
    start, end = number(record["run_start_cpu_s"]), number(record["run_end_cpu_s"])
    if end <= start:
        raise ValueError("Invalid run interval")
    anchors = record["anchors"]
    if not isinstance(anchors, list) or len(anchors) != 2:
        raise ValueError("Two synchronization anchors required")
    a, b = [(number(x["gpu_s"]), number(x["cpu_s"]), number(x["uncertainty_s"])) for x in anchors]
    if b[0] <= a[0] or b[1]-a[1] <= a[2]+b[2]:
        raise ValueError("Anchors must establish a monotonic clock mapping")
    rows, certain, possible = [], [], []
    last = -1.
    for sample in record["samples"]:
        t, memory = number(sample["gpu_s"]), number(sample["device_used_mib"])
        if t <= last:
            raise ValueError("GPU timestamps must increase")
        last = t
        if not a[0] <= t <= b[0]:
            rows.append(dict(status="outside_sync_range", cpu_interval_s=None))
            continue
        w = (t-a[0])/(b[0]-a[0])
        center, error = (1-w)*a[1]+w*b[1], (1-w)*a[2]+w*b[2]
        lo, hi = center-error, center+error
        status = ("active" if lo >= start and hi < end else
                  "inactive" if hi < start or lo >= end else "ambiguous")
        if status == "active":
            certain.append(memory)
        if status in ("active", "ambiguous"):
            possible.append(memory)
        rows.append(dict(status=status, cpu_interval_s=[lo, hi]))
    return dict(schema="daedalus.app_clock_review.v1", source_sha256=record["source_sha256"],
                rows=rows, certain_active_sample_peak_mib=max(certain, default=None),
                possible_active_sample_peak_mib=max(possible, default=None),
                unmapped_samples=sum(r["status"] == "outside_sync_range" for r in rows),
                scope="Bounds cover mapped samples only under the declared affine clock and "
                      "anchor uncertainties. Unmapped samples and inter-sample peaks remain unknown.")


def audit():
    record = dict(schema="daedalus.app_clock_alignment.v1", source_sha256="0"*64,
                  run_start_cpu_s=10., run_end_cpu_s=11.,
                  anchors=[dict(gpu_s=100., cpu_s=9., uncertainty_s=.02),
                           dict(gpu_s=102., cpu_s=11.01, uncertainty_s=.02)],
                  samples=[dict(gpu_s=t, device_used_mib=m) for t,m in
                           [(100.5,128), (101.,512), (101.5,256), (102.,768), (102.1,1024)]])
    return dict(schema="daedalus.app_clock_control.v1", synthetic=True, review=review(record))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, nargs="?", help="Private clock record")
    args = p.parse_args()
    print(json.dumps(review(json.loads(args.record.read_text())) if args.record else audit(), indent=2, allow_nan=False))
