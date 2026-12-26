"""Summarize manually supplied APP GPU samples without inferring a true peak."""
import argparse
import json
import math
from pathlib import Path
import re
from statistics import median


def number(value, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError("Expected a finite nonnegative measurement")
    return float(value)


def summarize(record):
    if record.get("schema") != "daedalus.app_gpu_samples.v1":
        raise ValueError("Unsupported sample schema")
    for key in ("run_id", "device_id"):
        if not isinstance(record.get(key), str) or not record[key]:
            raise ValueError("Missing run or device identity")
    if not isinstance(record.get("source_sha256"), str) or not re.fullmatch("[0-9a-f]{64}", record["source_sha256"]):
        raise ValueError("Invalid source digest")
    start, end = number(record["run_start_s"]), number(record["run_end_s"])
    interval = number(record["expected_interval_s"], positive=True)
    if end <= start:
        raise ValueError("Invalid run interval")
    samples = record.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("Samples required")
    parsed = []
    for row in samples:
        t, device = number(row["t_s"]), number(row["device_used_mib"])
        process = number(row["process_used_mib"]) if row.get("process_used_mib") is not None else None
        if process is not None and process > device:
            raise ValueError("Process memory exceeds device memory")
        if parsed and t <= parsed[-1][0]:
            raise ValueError("Sample timestamps must increase strictly")
        parsed.append((t, device, process))
    idle = [r for r in parsed if r[0] < start]
    active = [r for r in parsed if start <= r[0] < end]
    post = [r for r in parsed if r[0] >= end]
    baseline = median(r[1] for r in idle) if idle else None
    peak = max((r[1] for r in active), default=None)
    process = [r[2] for r in active if r[2] is not None]
    times = [start]+[r[0] for r in active]+[end]
    max_gap = max(b-a for a,b in zip(times, times[1:]))
    flags = []
    if not idle:
        flags.append("missing_idle_baseline")
    if not active:
        flags.append("no_active_samples")
    if not post:
        flags.append("missing_post_sample")
    if max_gap > 2*interval:
        flags.append("sampling_gap")
    if len(process) != len(active) or not process:
        flags.append("process_memory_incomplete")
    return dict(schema="daedalus.app_gpu_sample_summary.v1", run_id=record["run_id"],
                source_sha256=record["source_sha256"], device_id=record["device_id"],
                idle_samples=len(idle), active_samples=len(active), post_samples=len(post),
                idle_device_median_mib=baseline, observed_device_peak_mib=peak,
                observed_device_delta_mib=peak-baseline if peak is not None and baseline is not None else None,
                observed_process_peak_mib=max(process) if process else None,
                max_active_gap_s=max_gap, flags=flags,
                scope="Sampled observations only. Device deltas may include other processes. "
                      "The true peak between samples is unknown. This does not verify APP execution.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="Private manually supplied sample record")
    print(json.dumps(summarize(json.loads(parser.parse_args().record.read_text())), indent=2, allow_nan=False))
