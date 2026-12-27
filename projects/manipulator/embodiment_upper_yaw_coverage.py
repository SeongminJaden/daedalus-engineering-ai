"""Update discrete wall coverage with the independently commissioned yaw indicator."""
import copy

from . import embodiment_upper_relay_coverage as prior
from . import embodiment_upper_wall_yaw_indicator as yaw

io, split = prior.io, prior.split
CONTROL = ("embodiment-wall-coverage-upper-relay-v5.json", "7c9065d193c1525d0a265be97ccaa2722ee1d303c1cfc7507c9018dcf3d2aa22")
INDICATOR = ("embodiment-upper-wall-yaw-indicator-v1.json",
             "10aa6444304cff0d966ee96623001dbce2c85798223dfc33bfacf20932ad58f9")


def audit():
    control, report, plant = map(io.pinned, (CONTROL, INDICATOR, yaw.prior.UPPER))
    result = report["result"]
    run, assessment = result["run"], result["assessment"]
    if (report["sources"].get(yaw.prior.UPPER[0]) != yaw.prior.UPPER[1]
            or report["offset_um"] != 10 or report["identity"] != plant["identity"]
            or report["task_protocol"] != plant["task_protocol"]
            or split.digest(report["release"]) != report["release_sha256"]
            or report["release"] == plant["release"]):
        raise ValueError("Unmatched upper yaw release")
    if run is None:
        if assessment["metrics"] is not None or assessment["trace_sha256"] is not None:
            raise ValueError("Fabricated yaw evidence")
        evidence = dict(metrics={}, passed=None, action=None, task_trace=None)
    else:
        yaw.prior.upper.prior.check_run(run, report["release"], 64, set())
        if split.digest(run["trace"]) != assessment["trace_sha256"] or assessment["goal_m"] != report["task_protocol"]["goal_m"]:
            raise ValueError("Changed upper yaw trace")
        evidence = dict(metrics=dict(assessment["metrics"], mass_kg=plant["identity"]["mass_kg"], task_s=2.),
                        passed=assessment["passed"], action="issued", task_trace=assessment["trace_sha256"])
    decisions = copy.deepcopy(control["decisions"])
    baseline = io.pinned(prior.prior.prior.PRIOR)
    for context, requirements in decisions.items():
        for decision in requirements.values():
            design = decision["designs"]["3.60"]
            matches = [s for s in design["samples"] if (s["offset_um"], s["cell"]) == (10, "yaw_indicator")]
            if not matches:
                continue
            sample, = matches
            if sample["task_trace"] is not None:
                raise ValueError("Upper yaw indicator already observed")
            sample.update(split.verdict(evidence, baseline["caps"][context]))
            sample["task_trace"] = evidence["task_trace"]
            statuses = [design["nominal_status"], *(s["status"] for s in design["samples"])]
            design["status"] = "ineligible" if "ineligible" in statuses else "eligible" if all(
                s == "eligible" for s in statuses) else "unknown"
            design["observed"] = 4 + sum(bool(s["task_trace"]) for s in design["samples"])
            eligible = [w for w, r in decision["designs"].items() if r["status"] == "eligible"]
            eligible.sort(key=lambda w: (baseline["nominal_identities"][w]["mass_kg"], w))
            decision.update(eligible=eligible, selected=next(iter(eligible), None))
    return dict(schema="daedalus.wall_coverage_update.v6", sources=dict((CONTROL, INDICATOR)),
                decisions=decisions, scope="The upper yaw indicator is observed. "
                "The upper yaw relay and continuous tolerance remain unverified.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
