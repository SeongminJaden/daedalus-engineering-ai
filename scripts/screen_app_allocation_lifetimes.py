"""Model overlap of declared GPU allocations with uncertain lifetimes."""
import argparse
import json
from pathlib import Path

from scripts.summarize_app_gpu_samples import number


def peak(intervals):
    events = []
    for start, end, size in intervals:
        if start < end:
            events.extend(((start, size), (end, -size)))
    live = maximum = 0.
    witness = None
    # Releases precede allocations at the same time for half-open lifetimes.
    for time, delta in sorted(events):
        live += delta
        if live > maximum:
            maximum, witness = live, time
    return maximum, witness


def review(allocations):
    if not isinstance(allocations, list) or not allocations:
        raise ValueError("Allocation list required")
    certain, possible, ids, total = [], [], set(), 0.
    for a in allocations:
        key = a.get("allocation_id")
        if not isinstance(key, str) or not key or key in ids:
            raise ValueError("Unique physical allocation IDs required")
        ids.add(key)
        size = number(a["size_mib"])
        s0, s1 = (number(v) for v in a["start_range_s"])
        e0, e1 = (number(v) for v in a["end_range_s"])
        if s0 > s1 or e0 > e1 or s0 >= e1:
            raise ValueError("Invalid lifetime bounds")
        total += size
        certain.append((s1, e0, size))
        possible.append((s0, e1, size))
    low, low_t = peak(certain)
    high, high_t = peak(possible)
    return dict(schema="daedalus.app_allocation_overlap.v1", allocations=len(ids),
                sum_all_mib=total, guaranteed_overlap_peak_mib=low,
                possible_overlap_peak_mib=high, guaranteed_witness_s=low_t,
                possible_witness_s=high_t,
                scope="Bounds on modeled live allocations under independent timing intervals. "
                      "Allocator caching, fragmentation, driver overhead and other processes are excluded.")


def audit():
    rows = []
    for shift in (0., .3):
        allocations = [
            dict(allocation_id="scene", size_mib=512, start_range_s=[0, 0], end_range_s=[4, 4]),
            dict(allocation_id="scratch", size_mib=384, start_range_s=[1, 1.1], end_range_s=[2, 2.1]),
            dict(allocation_id="output", size_mib=256, start_range_s=[2+shift, 2.1+shift],
                 end_range_s=[3+shift, 3.1+shift])]
        rows.append(dict(output_delay_s=shift, **screen(allocations, 1024)))
    return dict(schema="daedalus.app_allocation_control.v1", synthetic=True, rows=rows)


def screen(allocations, budget_mib):
    budget = number(budget_mib, positive=True)
    result = review(allocations)
    low, high = result["guaranteed_overlap_peak_mib"], result["possible_overlap_peak_mib"]
    status = "model_exceeds_budget" if low > budget else "model_within_budget" if high <= budget else "uncertain_overlap"
    return dict(**result, budget_mib=budget, modeled_status=status,
                execution_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, nargs="?", help="Private allocation model; omit for synthetic control")
    args = parser.parse_args()
    record = json.loads(args.record.read_text()) if args.record else None
    result = screen(record["allocations"], record["budget_mib"]) if record else audit()
    print(json.dumps(result, indent=2, allow_nan=False))
