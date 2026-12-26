"""Review repeated, declared APP factorial blocks without inferring causal effects."""
import argparse
import json
from pathlib import Path

from scripts.review_app_factorial_samples import CASES, review, sources


def audit(blocks):
    if not isinstance(blocks, list) or not 2 <= len(blocks) <= 8:
        raise ValueError("Expected two to eight declared repeat blocks")
    seen_runs, seen_blocks, settings = set(), set(), set()
    results, incomplete = {}, []
    for block in blocks:
        block_id, rows = block["block_id"], block["records"]
        if not isinstance(block_id, str) or not block_id or block_id in seen_blocks:
            raise ValueError("Unique block IDs required")
        seen_blocks.add(block_id)
        result = review(rows)
        for row in rows:
            sample = row["samples"]
            run_id = sample["run_id"]
            if run_id in seen_runs:
                raise ValueError("Run reused across blocks")
            seen_runs.add(run_id)
            settings.add((sample["device_id"], sample["expected_interval_s"],
                          round(sample["run_end_s"]-sample["run_start_s"], 9), row.get("copies")))
        results[block_id] = result["contrasts"]
        if result["contrasts"] is None:
            incomplete.append(block_id)
    blockers = []
    if incomplete:
        blockers.append("incomplete_blocks")
    if len(settings) != 1:
        blockers.append("inconsistent_repeat_settings")
    ranges = None
    if not blockers:
        ranges = {}
        for key in next(iter(results.values())):
            values = [r[key] for r in results.values()]
            ranges[key] = dict(min_mib=min(values), max_mib=max(values), span_mib=max(values)-min(values))
    return dict(schema="daedalus.app_factorial_repeats.v1", block_contrasts=results,
                blockers=blockers, incomplete_blocks=incomplete, observed_ranges=ranges,
                execution_verified=False,
                scope="Ranges across declared complete repeat blocks only. Not confidence intervals, "
                      "causal effects or proof of APP execution. Run ordering and independence are unverified.")


def controls():
    pins = sources()
    blocks = []
    for i, peaks in enumerate(((100,140,180,245),(102,143,179,250))):
        rows = []
        for name, peak in zip(CASES, peaks, strict=True):
            rows.append(dict(copies=1, process_identity_verified=True,
                samples=dict(schema="daedalus.app_gpu_samples.v1",run_id=f"synthetic-{i}-{name}",
                    device_id="synthetic",source_sha256=pins[name],run_start_s=1.,run_end_s=2.,
                    expected_interval_s=.25, samples=[
                        dict(t_s=0.,device_used_mib=20,process_used_mib=0),
                        *[dict(t_s=t,device_used_mib=peak+20,process_used_mib=peak)
                          for t in (1.,1.25,1.5,1.75)],
                        dict(t_s=2.,device_used_mib=20,process_used_mib=0)])))
        blocks.append(dict(block_id=f"synthetic-{i}", records=rows))
    incomplete = json.loads(json.dumps(blocks))
    incomplete[1]["records"].pop()
    return dict(synthetic=True, complete=audit(blocks), incomplete=audit(incomplete))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, nargs="?", help="Private repeat blocks")
    args = parser.parse_args()
    print(json.dumps(audit(json.loads(args.records.read_text())) if args.records else controls(),
                     indent=2, allow_nan=False))
