"""Separate footprint-dependent depth flags from persistent ones by normal class."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_orientation_signals import ROOT, EXPORT, SOURCE, bushings, load, tilt

SIGNALS = "eedfdd32feca910493f5d92813a1b203af72f60668fe9c792839864202464322"
REFERENCE = "a02751359e79bb4fb51a3c69296adbfaef57c45e681c015f7fbe1e905db8b69c"
SPANS = (.5, 1, 2, 4)


def decisions(values):
    v = np.asarray(values)
    if v.ndim != 1 or not np.all(np.isfinite(v) & (v >= 0) & (v <= 180)):
        raise ValueError("Expected finite angles in degrees")
    return "".join("1" if a > 5 else "0" for a in v)


def sample(source, candidate):
    """Measure a candidate without assuming its normals or WEB identity."""
    if not source or source.keys() != candidate.keys():
        raise ValueError("Different bushing placements")
    result = {}
    for name, original in sorted(source.items()):
        center = original.bounds.mean(axis=0)[[0, 2]]
        angles = np.stack([tilt(candidate[name], center, s) for s in SPANS], axis=1)
        for j, row in enumerate(angles):
            result[name, j] = row
    return result


def study(path):
    original = ROOT / "complex-workcell-001.glb"
    if sha256(original.read_bytes()).hexdigest() != SOURCE or sha256(path.read_bytes()).hexdigest() != EXPORT:
        raise ValueError("Expected WEB 400 pair")
    signals = load("workcell-orientation-signals-v1.json", SIGNALS)
    ref = load("workcell-web-400-probe-spans.json", REFERENCE)
    samples = sample(bushings(original), bushings(path))
    counts = {key: Counter() for key in ("00", "01", "10", "11")}
    subset = []
    values = np.stack(list(samples.values()))
    for i, record in enumerate(ref["spans"]):
        column = values[:, i]
        if (record["span_mm"] != SPANS[i] or (column > 5).sum() != record["export_sites_above_5_deg"]
                or abs(column.max() - record["export_max_deg"]) > 1e-6):
            raise ValueError("Span reference drift")
    for site in signals["sites"]:
        name, j = site["name"], site["site"]
        angles = samples.pop((name, j))
        if abs(angles[1] - site["depth_deg"]) > 1e-6:
            raise ValueError("Site alignment drift")
        normals = decisions([site["export_face_deg"], site["export_interpolated_deg"]])
        bits = decisions(angles)
        counts[normals][bits] += 1
        if normals == "00" and bits[1] == "1":
            subset.append(dict(name=name, site=j, tilt_deg=angles.tolist(), decisions=bits))
    if samples or sum(row["1111"] for row in counts.values()) != ref["same_sites_above_5_deg_at_every_span"]:
        raise ValueError("Unmatched sites or persistence drift")
    return dict(schema="daedalus.orientation_spans.v1", source_sha256=SOURCE, export_sha256=EXPORT,
                signals_sha256=SIGNALS, span_reference_sha256=REFERENCE, spans_mm=SPANS,
                normal_order=["face", "interpolated"], threshold_deg_exclusive=5,
                counts_by_normals=counts, depth_only_at_1_mm=subset)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, sort_keys=True, allow_nan=False))
