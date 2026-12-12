"""Signed support-height steps across adjacent rollers with independent phases."""
import argparse
import hashlib
import json
from itertools import pairwise
from pathlib import Path


def neighbor_steps(record, asset):
    rows = []
    profiles = record[asset]["profiles"]
    for i, ((left_axis, right_axis), (left, right)) in enumerate(
            zip(pairwise(record["axes_xy_m"]), pairwise(profiles), strict=True)):
        if left_axis[0] >= right_axis[0]:
            raise ValueError("Expected increasing roller X coordinates")
        offset = 1000 * (right_axis[1] - left_axis[1])
        lower = offset + right["min_mm"] - left["max_mm"]
        upper = offset + right["max_mm"] - left["min_mm"]
        sampled_low = offset + right["sampled_min_mm"] - left["sampled_max_mm"]
        sampled_high = offset + right["sampled_max_mm"] - left["sampled_min_mm"]
        rows.append(dict(left=i, right=i+1, minimum_step_mm=lower, maximum_step_mm=upper,
                         sampled_minimum_step_mm=sampled_low, sampled_maximum_step_mm=sampled_high))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("measurements", type=Path)
    data = cli.parse_args().measurements.read_bytes()
    record = json.loads(data)
    print(json.dumps(dict(job=record["job"], follower_width_m=record["follower_width_m"],
                          measurements_sha256=hashlib.sha256(data).hexdigest(),
                          source=neighbor_steps(record, "source"), decoded=neighbor_steps(record, "decoded")),
                     indent=2, allow_nan=False))
