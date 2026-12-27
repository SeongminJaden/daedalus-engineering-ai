"""Extend discrete wall coverage with the independently executed upper relay."""
import copy

from . import embodiment_upper_wall_relay as relay
from . import embodiment_upper_wall_coverage as prior

io, split = prior.io, prior.split
CONTROL = ("embodiment-wall-coverage-upper-v4.json", "befbcdb55d90e6a97c3513b7d1021db90973ea45286971420d13c2fe91aa7651")
RELAY = ("embodiment-upper-wall-relay-v1.json",
         "f676cd7ab21a3371ed99c0e36054beaa42b40581abcba4fd417d780797d06afc")


def audit():
    control, report, plant = map(io.pinned, (CONTROL, RELAY, relay.UPPER))
    row, registration = report["result"], report["registration"]
    if (report["sources"].get(relay.UPPER[0]) != relay.UPPER[1] or report["offset_um"] != 10
            or report["identity"] != plant["identity"] or report["release"] != plant["release"]
            or report["release_sha256"] != plant["release_sha256"]):
        raise ValueError("Unmatched upper-wall relay")
    if row is None:
        if report["status"] != "blocked_commissioning":
            raise ValueError("Missing relay evidence")
        evidence = dict(metrics={}, passed=None, action=None, task_trace=None)
    else:
        relay.lower.validate(row, registration, plant, report["release"])
        run, assessment = row["run"], row["assessment"]
        if run is None:
            evidence = dict(metrics={}, passed=None, action=None, task_trace=None)
        else:
            evidence = dict(metrics=dict(assessment["metrics"], mass_kg=plant["identity"]["mass_kg"], task_s=2.),
                            passed=assessment["passed"], action="issued", task_trace=assessment["trace_sha256"])
    decisions = copy.deepcopy(control["decisions"])
    baseline = io.pinned(prior.prior.PRIOR)
    for context, requirements in decisions.items():
        for decision in requirements.values():
            design = decision["designs"]["3.60"]
            matches = [s for s in design["samples"] if (s["offset_um"], s["cell"]) == (10, "original_relay")]
            if not matches:
                continue
            sample, = matches
            if sample["task_trace"] is not None:
                raise ValueError("Upper relay already observed")
            sample.update(split.verdict(evidence, baseline["caps"][context]))
            sample["task_trace"] = evidence["task_trace"]
            statuses = [design["nominal_status"], *(s["status"] for s in design["samples"])]
            design["status"] = "ineligible" if "ineligible" in statuses else "eligible" if all(
                s == "eligible" for s in statuses) else "unknown"
            design["observed"] = 4 + sum(bool(s["task_trace"]) for s in design["samples"])
            eligible = [w for w, r in decision["designs"].items() if r["status"] == "eligible"]
            eligible.sort(key=lambda w: (baseline["nominal_identities"][w]["mass_kg"], w))
            decision.update(eligible=eligible, selected=next(iter(eligible), None))
    return dict(schema="daedalus.wall_coverage_update.v5", sources=dict((CONTROL, RELAY)),
                decisions=decisions, scope="Two upper-wall original-reset cells observed. "
                "Upper yaw cells and continuous tolerance remain unverified.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
