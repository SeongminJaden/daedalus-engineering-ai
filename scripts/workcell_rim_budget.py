"""Allocate rim rays for WEB 400 under bounded column assignment error."""
from hashlib import sha256
import json

from scripts import workcell_bore_cycle as cycle

ROOT = cycle.inspection.entry.ROOT
PHASE = "4a134eef299735eef42f3b5d54179365bb98bf2e49fdcd02ed7840221aec8e6c"


def requirements(cases):
    if set(cases) != cycle.inspection.entry.ROSTER:
        raise ValueError("Expected 36 named bushings")
    counts = {}
    for name, layouts in cases.items():
        covered = [layouts[str(n)]["covered"] for n in (128, 256, 512)]
        if not all(type(v) is bool for v in covered) or not covered[-1] or covered != sorted(covered):
            raise ValueError("Unresolved or inconsistent nested coverage")
        counts[name] = (128, 256, 512)[covered.index(True)]
    return counts


def allocate(counts, uncertainty):
    if type(uncertainty) is not int or not 0 <= uncertainty <= 8:
        raise ValueError("Invalid column uncertainty")
    return {f"bushing-{i}-{j}": max(counts[f"bushing-{i}-{k}"]
                                     for k in range(max(0, j-uncertainty), min(9, j+uncertainty+1)))
            for i in range(4) for j in range(9)}


def report():
    raw = (ROOT / "workcell-bore-phase-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PHASE:
        raise ValueError("Rim archive changed")
    counts = requirements(json.loads(raw)["cases"])
    layouts = cycle.report()["schedules"]
    rows = []
    for uncertainty in (0, 1, 8):
        allocation = allocate(counts, uncertainty)
        loads = {key: [sum(allocation[n] for n in frame) for frame in frames]
                 for key, frames in layouts.items()}
        rows.append(dict(column_error=uncertainty, rays=allocation, total=sum(allocation.values()),
                         by_frame=loads, peak={k: max(v) for k, v in loads.items()}))
    return dict(schema="daedalus.rim_budget.v1", phase_sha256=PHASE,
                uniform_total=max(counts.values()) * len(counts), cases=rows,
                scope="Retrospective WEB 400 isolated rim coverage within 50 micrometers. "
                      "Row known, column labels may be displaced without wrap. Only the count "
                      "assignment changes. Axes and geometry stay registered. No GPU timing.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
