"""Evaluate identity and image-plane displacement from paired marker detections."""

import argparse
from collections.abc import Mapping
import json
import math
from pathlib import Path


def _detection(view, name):
    ids = view.get("ids") if isinstance(view, Mapping) else None
    if not isinstance(ids, list) or any(type(i) is not int or i < 0 for i in ids):
        raise ValueError(f"{name} requires a list of nonnegative integer ids")
    corners = view.get("corners_px")
    if corners is not None:
        if (len(ids) != 1 or not isinstance(corners, list) or len(corners) != 4
                or any(not isinstance(point, list) or len(point) != 2
                       or any(type(v) not in (int, float) or not math.isfinite(v) for v in point)
                       for point in corners)):
            raise ValueError(f"{name} requires one ID and four finite xy pairs for corners_px")
    return ids, corners


def _outcome(source_ids, observed_ids, expected_id):
    if source_ids != [expected_id]:
        return "excluded_source"
    if not observed_ids:
        return "missed"
    if len(observed_ids) > 1:
        return "multiple"
    return "retained" if observed_ids == source_ids else "wrong_id"


def evaluate(source: Mapping, observed: Mapping, *, expected_id: int) -> dict:
    """Compare matched view keys, conditioning retention on unique source recognition.

    Each record contains an ids list and optionally four corresponding corners_px
    in marker order. Displacements use observed minus source pixel coordinates.
    """
    if type(expected_id) is not int or expected_id < 0:
        raise ValueError("expected_id must be a nonnegative integer")
    if not isinstance(source, Mapping) or not isinstance(observed, Mapping) or not source:
        raise ValueError("Provide two nonempty view mappings")
    if source.keys() != observed.keys():
        raise ValueError(f"View keys differ. Missing {source.keys() - observed.keys()}, "
                         f"unexpected {observed.keys() - source.keys()}")

    counts = dict(retained=0, missed=0, wrong_id=0, multiple=0, excluded_source=0)
    views = {}
    for name, reference in source.items():
        src_ids, src = _detection(reference, f"source {name}")
        obs_ids, obs = _detection(observed[name], f"observed {name}")
        outcome = _outcome(src_ids, obs_ids, expected_id)
        counts[outcome] += 1
        row = dict(source_ids=src_ids, observed_ids=obs_ids, outcome=outcome)
        if outcome == "retained" and src is not None and obs is not None:
            delta = [(x - u, y - v) for (u, v), (x, y) in zip(src, obs)]
            row["center_shift_px"] = [sum(axis) / 4 for axis in zip(*delta)]
            row["corner_rms_px"] = math.hypot(*(v for pair in delta for v in pair)) / 2
        views[name] = row

    eligible = len(views) - counts["excluded_source"]
    return dict(expected_id=expected_id, total_views=len(views), eligible_views=eligible,
                eligible_rate=eligible / len(views),
                retention_rate=counts["retained"] / eligible if eligible else None,
                counts=counts, views=views)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("observed", type=Path)
    parser.add_argument("--expected-id", type=int, required=True)
    args = parser.parse_args()
    try:
        report = evaluate(json.loads(args.source.read_text(encoding="utf-8")),
                          json.loads(args.observed.read_text(encoding="utf-8")),
                          expected_id=args.expected_id)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
