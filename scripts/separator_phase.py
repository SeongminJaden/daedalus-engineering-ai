"""Measure the fraction of periodic grid offsets that miss every interior obstruction."""
import json
from math import floor

from scripts.separator_intervals import control, study as intervals, union

OPENINGS_MM = (6.25,6.30,6.35,6.40,6.45,6.48,6.49)
PITCHES_MM = (1,2,5,10,20)


def sensitivity(spans,pitch):
    projected = []
    for left,right in spans:
        if right-left>=pitch:
            projected = [[0,pitch]]
            break
        a = left-floor(left/pitch)*pitch
        b = a+(right-left)
        projected.append([a,min(b,pitch)])
        if b>pitch:
            projected.append([0,b-pitch])
    hits = union(projected)
    covered = sum(b-a for a,b in hits)
    return dict(pitch_mm=pitch,detected_offsets_mm=hits,
                false_clear_fraction=max(0.,1-covered/pitch) if spans else None)


def study(blob):
    cases = []
    for g in OPENINGS_MM:
        row = intervals(blob,opening_mm=g)
        spans = row["interior_union_mm"]
        cases.append(dict(opening_mm=g,interior_obstructed=bool(spans),spans_mm=spans,
                          grids=[sensitivity(spans,p) for p in PITCHES_MM]))
    return dict(schema="daedalus.separator_phase.v1",source_sha256=row["source_sha256"],
                candidate_sha256=row["candidate_sha256"],interior_bounds_mm=row["interior_bounds_mm"],
                cases=cases,scope="Uniform offset over one pitch from X=0. All four cables share the grid. "
                "No extra probes. Interval endpoints have zero measure. Null marks a clear interior.")


if __name__ == "__main__":
    print(json.dumps(study(control()),indent=2,allow_nan=False))
