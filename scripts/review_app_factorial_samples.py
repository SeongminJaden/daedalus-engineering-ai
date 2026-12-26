"""Review a declared four-case APP sample contrast without inferring GPU causality."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.plan_app_residency_controls import REPORT, REPORT_SHA
from scripts.screen_app_source_allocations import source_row
from scripts.summarize_app_gpu_samples import summarize

CASES = ("surface-128-512.glb", "surface-768-512.glb",
         "surface-128-4096.glb", "surface-768-4096.glb")


def sources():
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Pinned source report changed")
    rows = {r["name"]: r["sha256"] for r in json.loads(raw)["rows"]}
    return {name: rows[name] for name in CASES}


def review(records):
    if not isinstance(records, list):
        raise ValueError("Sample record list required")
    pins = sources()
    by_hash = {sha: name for name,sha in pins.items()}
    found, runs, settings, blockers = {}, set(), set(), []
    for item in records:
        summary = summarize(item["samples"])
        name = by_hash.get(summary["source_sha256"])
        if name is None or name in found or summary["run_id"] in runs:
            raise ValueError("Unknown source, duplicate case or repeated run")
        runs.add(summary["run_id"])
        record = item["samples"]
        copies = item.get("copies")
        if type(copies) is not int or copies not in (1,2):
            blockers.append("copies_unverified:"+name)
            copies = None
        settings.add((summary["device_id"], record["expected_interval_s"],
                      round(record["run_end_s"]-record["run_start_s"], 9), copies))
        if item.get("process_identity_verified") is not True:
            blockers.append("process_identity_unverified:"+name)
        if summary["flags"] or summary["observed_process_peak_mib"] is None:
            blockers.append("incomplete_samples:"+name)
        found[name] = summary["observed_process_peak_mib"]
    missing = [name for name in CASES if name not in found]
    if len(settings) > 1:
        blockers.append("inconsistent_device_or_sampling_settings")
    contrast = None
    if not missing and not blockers:
        base, geometry, texture, both = (found[name] for name in CASES)
        contrast = dict(geometry_at_small_texture_mib=geometry-base,
                        texture_at_small_geometry_mib=texture-base,
                        interaction_mib=both-geometry-texture+base)
    return dict(schema="daedalus.app_factorial_sample_review.v1", observed_process_peaks_mib=found,
                missing=missing, blockers=blockers, contrasts=contrast,
                status="declared_comparable" if contrast else "unresolved",
                execution_verified=False,
                scope="Contrasts of declared sampled process peaks, not true peaks or causal effects. "
                      "Identity, run settings and copies require independent evidence. No credits are changed.")


def audit():
    pins = sources()
    rows = []
    for name, peak in zip(CASES, (100,140,180,245), strict=True):
        samples = [dict(t_s=t, device_used_mib=peak+20, process_used_mib=peak)
                   for t in (1.,1.25,1.5,1.75)]
        samples.insert(0, dict(t_s=0.,device_used_mib=20,process_used_mib=0))
        samples.append(dict(t_s=2.,device_used_mib=20,process_used_mib=0))
        rows.append(dict(copies=1, process_identity_verified=True,
                         samples=dict(schema="daedalus.app_gpu_samples.v1",run_id="synthetic-"+name,
                                      device_id="synthetic",source_sha256=pins[name],
                                      run_start_s=1.,run_end_s=2.,expected_interval_s=.25,samples=samples)))
    return dict(schema="daedalus.app_factorial_control.v1", synthetic=True,
                complete=review(rows), incomplete=review(rows[:-1]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record",type=Path,nargs="?",help="Private sample records; omit for synthetic control")
    args = p.parse_args()
    print(json.dumps(review(json.loads(args.record.read_text())) if args.record else audit(),
                     indent=2,allow_nan=False))
