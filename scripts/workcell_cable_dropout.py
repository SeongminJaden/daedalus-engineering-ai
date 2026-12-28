"""Bound uninterrupted contact samples under translation, tilt and one lost tick."""
import hashlib
import json
import math
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-cable-tilt.json"
DIGEST = "8ba34b7956bea6e353eab812575be25c3c712852735ff0b507514e86f8c35819"
JITTER = .0005
HITS = 5


def bounds(duration, hz, drops):
    if duration < 0 or not 0 < hz < 1 / (2 * JITTER) or drops not in (0, 1):
        raise ValueError("Expected ordered sampling and at most one lost tick")
    n = math.floor(max(0, duration - 2 * JITTER) * hz)
    retained = max(0, n - drops)
    return dict(hz=hz, guaranteed_ticks=n, retained=retained,
                longest_run_lower_bound=math.ceil(retained / (drops + 1)))


def report():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected cable geometry archive")
    records = {(r["model"], r["angle_deg"]): r for r in json.loads(raw)["rows"]}
    rows = []
    for angle in sorted(a for model, a in records if model == "source"):
        row = dict(tilt_deg=angle)
        rows.append(row)
        if records["source", angle]["outer_s"]:
            row.update(status="source_clearance_unproven")
            continue
        (start, stop), = records["export", angle]["inner_s"]["2"]
        duration = stop - start
        rates = {}
        for name, dropped, field in (("intact", 0, "retained"), ("any_after_loss", 1, "retained"),
                                     ("consecutive_after_loss", 1, "longest_run_lower_bound")):
            rates[name] = next(hz for hz in range(1, 1000) if bounds(duration, hz, dropped)[field] >= HITS)
        row.update(status="source_clear", common_duration_s=duration, sufficient_integer_hz=rates,
                   one_loss=[bounds(duration, hz, 1) for hz in (200, 250, 300, 400, 500)])
    return dict(schema="daedalus.cable_dropout.v1", parent_sha256=DIGEST, jitter_s=JITTER, hits=HITS,
                rows=rows, scope="Cable 2 in archived WEB 400 geometry. Arbitrary clock phase. "
                "A lost scheduled tick interrupts a run. Bounds use only the common contact interval.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
