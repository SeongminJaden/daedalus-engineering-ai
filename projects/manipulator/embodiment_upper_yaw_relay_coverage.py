"""Complete the discrete wall record with the upper yaw relay."""
import copy

from . import embodiment_upper_yaw_coverage as prior
from . import embodiment_upper_wall_yaw_relay as relay

io, split = prior.io, prior.split
CONTROL = ("embodiment-wall-coverage-upper-yaw-v6.json", "3f111e29b52e4ab5c5394e25cc6fb229c8f86cdc525d820ffa8fb2650fb610bd")
RELAY = ("embodiment-upper-wall-yaw-relay-v1.json",
         "e6d71910df87de1a9af07b63098810163bd3659a09199fd1dc681737e4c17d5d")


def audit():
    control, report, yaw = map(io.pinned, (CONTROL, RELAY, prior.INDICATOR))
    if (report["sources"].get(prior.INDICATOR[0]) != prior.INDICATOR[1]
            or report["offset_um"] != 10 or report["identity"] != yaw["identity"]
            or report["release"] != yaw["release"] or report["release_sha256"] != yaw["release_sha256"]):
        raise ValueError("Unmatched upper yaw relay")
    row = report["result"]
    if row is None:
        if report["status"] != "blocked_commissioning":
            raise ValueError("Missing relay evidence")
        evidence = dict(metrics={}, passed=None, action=None, task_trace=None)
    else:
        relay.prior.lower.validate(row, report["registration"], yaw, report["release"])
        run, assessment = row["run"], row["assessment"]
        evidence = (dict(metrics={}, passed=None, action=None, task_trace=None) if run is None else
                    dict(metrics=dict(assessment["metrics"], mass_kg=yaw["identity"]["mass_kg"], task_s=2.),
                         passed=assessment["passed"], action="issued", task_trace=assessment["trace_sha256"]))
    decisions = copy.deepcopy(control["decisions"])
    baseline = io.pinned(prior.prior.prior.prior.PRIOR)
    for context, requirements in decisions.items():
        for decision in requirements.values():
            design = decision["designs"]["3.60"]
            matches = [s for s in design["samples"] if (s["offset_um"], s["cell"]) == (10, "yaw_relay")]
            if not matches:
                continue
            sample, = matches
            if sample["task_trace"] is not None:
                raise ValueError("Upper yaw relay already observed")
            sample.update(split.verdict(evidence, baseline["caps"][context]))
            sample["task_trace"] = evidence["task_trace"]
            statuses = [design["nominal_status"], *(s["status"] for s in design["samples"])]
            design["status"] = "ineligible" if "ineligible" in statuses else "eligible" if all(
                s == "eligible" for s in statuses) else "unknown"
            design["observed"] = 4 + sum(bool(s["task_trace"]) for s in design["samples"])
            eligible = [w for w, r in decision["designs"].items() if r["status"] == "eligible"]
            eligible.sort(key=lambda w: (baseline["nominal_identities"][w]["mass_kg"], w))
            decision.update(eligible=eligible, selected=next(iter(eligible), None))
    return dict(schema="daedalus.wall_coverage_update.v7", sources=dict((CONTROL, RELAY)),
                decisions=decisions, scope="Twelve discrete cells for 3.60 mm. "
                "Continuous tolerance, full-batch duty and hardware remain unverified.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
