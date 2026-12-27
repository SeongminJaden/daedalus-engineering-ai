"""Update discrete wall coverage with the independently measured relay cell."""
import copy

from . import embodiment_lower_wall_relay as lower

coverage, split = lower.coverage, lower.coverage.split
PRIOR = lower.CONTROL
RELAY = ("embodiment-lower-wall-relay-v1.json",
         "77728440c7100f2f06aa69576f368329138d4160ebebb063e3d77bcc14c5d84c")


def update(prior, relay):
    row = relay["result"]
    sample = prior["lower_sample"]
    registration = relay["registration"]
    if (relay["sources"].get(PRIOR[0]) != PRIOR[1] or relay["offset_um"] != -10
            or row["start"] != dict(identity=sample["identity"], release_sha256=sample["release_sha256"])
            or relay["commission"] != sample["commission"]
            or split.digest(registration["body"]) != registration["sha256"]
            or relay["goal_m"] != registration["body"]["selected_goal_m"]):
        raise ValueError("Unmatched lower-wall relay evidence")
    run, assessment = row["run"], row["assessment"]
    if run is not None:
        if (run["ticks"] != 64 or split.digest(run["trace"]) != assessment["trace_sha256"]
                or assessment["goal_m"] != relay["goal_m"]):
            raise ValueError("Changed lower-wall relay trace")
        metrics = dict(assessment["metrics"], mass_kg=sample["identity"]["mass_kg"], task_s=2.)
        evidence = dict(metrics=metrics, passed=assessment["passed"], action="issued",
                        task_trace=assessment["trace_sha256"])
    else:
        if assessment["metrics"] is not None or assessment["trace_sha256"] is not None:
            raise ValueError("Fabricated missing evidence")
        evidence = dict(metrics={}, passed=None, action=None, task_trace=None)
    decisions = copy.deepcopy(prior["decisions"])
    for context, requirements in decisions.items():
        for requirement, decision in requirements.items():
            row = decision["designs"]["3.60"]
            for offset in row["samples"]:
                if (offset["offset_um"], offset["cell"]) != (-10, "original_relay"):
                    continue
                offset.update(split.verdict(evidence, prior["caps"][context]))
                offset["task_trace"] = evidence["task_trace"]
            statuses = [row["nominal_status"], *(x["status"] for x in row["samples"])]
            row["status"] = "ineligible" if "ineligible" in statuses else "eligible" if all(
                s == "eligible" for s in statuses) else "unknown"
            row["observed"] = 4 + sum(bool(x["task_trace"]) for x in row["samples"])
            eligible = [w for w, r in decision["designs"].items() if r["status"] == "eligible"]
            eligible.sort(key=lambda w: (prior["nominal_identities"][w]["mass_kg"], w))
            decision.update(eligible=eligible, selected=next(iter(eligible), None))
    return decisions


def audit():
    prior, relay = map(lower.io.pinned, (PRIOR, RELAY))
    return dict(schema="daedalus.wall_coverage_update.v1", sources=dict((PRIOR, RELAY)),
                decisions=update(prior, relay),
                scope="One additional discrete lower-wall original-relay cell. "
                      "No upper-wall or yaw-reset lower-wall result is inferred.")


if __name__ == "__main__":
    print(lower.io.io.prior.encoded(audit()), end="")
