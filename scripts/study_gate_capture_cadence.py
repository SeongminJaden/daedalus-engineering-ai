"""Measure capture-rate sensitivity of sampled gate occlusion."""
import json

from scripts import review_workcell_gate_return as gate
from scripts.prepare_workcell_gate_transfer import build
from scripts.study_gate_camera_occlusion import EYES, sample

TICKS = 200
RATES = (5, 10, 20, 25)


def trace():
    ref = gate.read_scene(gate.source_blob())
    actual = gate.read_scene(build("late"))
    rows = []
    for tick in range(TICKS + 1):
        time = tick / TICKS
        a, b = sample(ref, time, EYES["raised"]), sample(actual, time, EYES["raised"])
        rows.append(dict(tick=tick, newly_occluded=sum(not x and y for x,y in zip(a,b,strict=True))))
    return rows


def summarize(rows):
    if [r["tick"] for r in rows] != list(range(TICKS+1)):
        raise ValueError("Incomplete reference timeline")
    peak = max(r["newly_occluded"] for r in rows)
    active = [r["tick"] for r in rows if r["newly_occluded"]]
    schedules = []
    for rate in RATES:
        stride = TICKS // rate
        if TICKS % rate or stride % 2:
            raise ValueError("Rate cannot be represented at both phases")
        for phase in (0, stride//2):
            selected = rows[phase::stride]
            seen = [r["tick"] for r in selected if r["newly_occluded"]]
            schedules.append(dict(rate_hz=rate, phase_s=phase/TICKS, samples=len(selected),
                                  peak_newly_occluded=max(r["newly_occluded"] for r in selected),
                                  first_observed_s=seen[0]/TICKS if seen else None,
                                  last_observed_s=seen[-1]/TICKS if seen else None))
    return dict(reference_peak=peak, reference_first_s=active[0]/TICKS if active else None,
                reference_last_s=active[-1]/TICKS if active else None, schedules=schedules)


def audit():
    rows = trace()
    return dict(schema="daedalus.gate_capture_cadence.v1", synthetic=True,
                source_sha256=gate.SOURCE_SHA256, delayed_sha256=gate.sha(build("late")),
                view="raised", reference_hz=TICKS, rows=rows, **summarize(rows),
                scope="Gate bounds and pallet cell centers only. Discrete 200 Hz reference; "
                      "no continuous visibility, exposure, rendering or service performance is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
