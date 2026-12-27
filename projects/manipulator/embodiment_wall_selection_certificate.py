"""Summarize bottleneck margins for a finite, trace-linked wall selection."""
import math

from . import embodiment_upper_yaw_relay_coverage as prior

io = prior.io
CONTROL = ("embodiment-wall-coverage-upper-yaw-relay-v7.json", "0ca90785a31b1600a374a6118d19caf83e2c2357db289d9ea17798531a2d1c72")
NOMINAL = ("embodiment-four-cell-choice-v1.json",
           "195d04f57a04806fa4f323473537c0a9357e8f048e079c3623e5b358f4574be0")
CELLS = {"original_indicator", "original_relay", "yaw_indicator", "yaw_relay"}


def summarize(coverage, nominal):
    contexts = {}
    for context, requirements in coverage["decisions"].items():
        decision = requirements["both_at_every_cell"]
        design = decision["designs"]["3.60"]
        baseline = nominal["scenarios"][context]["four_cell_decision"]
        if set(baseline["designs"]["3.60"]["cells"]) != CELLS:
            raise ValueError("Incomplete nominal cell roster")
        rows = [dict(offset_um=0, cell=k, status=v["status"], margins=v["margins"],
                     trace=v["trace_sha256"]) for k, v in baseline["designs"]["3.60"]["cells"].items()]
        rows.extend(dict(offset_um=s["offset_um"], cell=s["cell"], status=s["status"],
                         margins=s["margins"], trace=s["task_trace"]) for s in design["samples"])
        expected = {(offset, cell) for offset in (-10, 0, 10) for cell in CELLS}
        if len(rows) != 12 or {(r["offset_um"], r["cell"]) for r in rows} != expected:
            raise ValueError("Changed wall grid")
        for row in rows:
            if row["status"] == "eligible" and not row["trace"]:
                raise ValueError("Eligible cell lacks a trace")
            if row["margins"] and (set(row["margins"]) != set(baseline["caps"]) or
                                   not all(math.isfinite(v) for v in row["margins"].values())):
                raise ValueError("Invalid margin vector")
        observed = [r for r in rows if r["trace"] and r["margins"]]
        statuses = [r["status"] for r in rows]
        status = "ineligible" if "ineligible" in statuses else "eligible" if all(
            s == "eligible" for s in statuses) else "unknown"
        if design["observed"] != len(observed) or design["status"] != status:
            raise ValueError("Inconsistent coverage decision")
        bottlenecks = {}
        for metric in baseline["caps"]:
            valid = [r for r in observed if metric in r["margins"]]
            if valid:
                worst = min(valid, key=lambda r: (r["margins"][metric], r["offset_um"], r["cell"]))
                bottlenecks[metric] = dict(margin=worst["margins"][metric], offset_um=worst["offset_um"],
                                           cell=worst["cell"], trace=worst["trace"])
        contexts[context] = dict(observed=len(observed), required=12, caps=baseline["caps"],
                                 bottlenecks=bottlenecks, design_status=design["status"],
                                 selected=decision["selected"],
                                 other_design_status=decision["designs"]["3.66"]["status"])
    return contexts


def audit():
    coverage, nominal = map(io.pinned, (CONTROL, NOMINAL))
    return dict(schema="daedalus.wall_selection_certificate.v1", sources=dict((CONTROL, NOMINAL)),
                contexts=summarize(coverage, nominal),
                scope="Finite synthetic grid only. Margins are cap minus measured value. "
                      "The other design has incomplete offset coverage. No continuous or physical guarantee.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
