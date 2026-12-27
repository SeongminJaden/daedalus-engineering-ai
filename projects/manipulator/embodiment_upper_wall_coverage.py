"""Add the observed upper-wall indicator to the discrete coverage record."""
import copy

from . import embodiment_wall_coverage_update as prior

io, split = prior.lower.io, prior.split
CONTROL = ("embodiment-wall-coverage-all-v3.json",
           "bd5e2d8ed62227d5f258fd018b70bf0346281a51b27d23b8625131f21434ce59")
UPPER = ("embodiment-upper-wall-indicator-v1.json",
         "fbbecd2ceeaa72de92e0c6d40dfa06428e4706dd9ba62ea2531db05765d668a5")


def audit():
    control, upper = map(io.pinned, (CONTROL, UPPER))
    nominal = io.pinned(prior.lower.cap.NOMINAL)
    baseline = io.pinned(prior.PRIOR)
    result = upper["result"]
    run, assessment = result["run"], result["assessment"]
    if (upper["sources"].get(prior.lower.cap.NOMINAL[0]) != prior.lower.cap.NOMINAL[1]
            or upper["section_mm"] != [40, 80, 3.61] or upper["offset_um"] != 10
            or upper["task_protocol"] != dict(nominal["task_protocol"], identity=upper["identity"])
            or split.digest(upper["release"]) != upper["release_sha256"]
            or upper["release"] == nominal["release"]):
        raise ValueError("Unmatched upper-wall evidence")
    if run is None:
        if assessment["metrics"] is not None or assessment["trace_sha256"] is not None:
            raise ValueError("Fabricated upper-wall evidence")
        evidence = dict(metrics={}, passed=None, action=None, task_trace=None)
    else:
        if (run["ticks"] != 64 or split.digest(run["trace"]) != assessment["trace_sha256"]
                or any(run["trace"][0][k] != v for k, v in upper["release"].items())
                or assessment["goal_m"] != upper["task_protocol"]["goal_m"]):
            raise ValueError("Changed upper-wall trace")
        evidence = dict(metrics=dict(assessment["metrics"], mass_kg=upper["identity"]["mass_kg"], task_s=2.),
                        passed=assessment["passed"], action="issued", task_trace=assessment["trace_sha256"])
    decisions = copy.deepcopy(control["decisions"])
    for context, requirements in decisions.items():
        for decision in requirements.values():
            row = decision["designs"]["3.60"]
            matches = [s for s in row["samples"] if (s["offset_um"], s["cell"]) == (10, "original_indicator")]
            if not matches:
                continue
            sample, = matches
            if sample["task_trace"] is not None:
                raise ValueError("Upper-wall cell already observed")
            sample.update(split.verdict(evidence, baseline["caps"][context]))
            sample["task_trace"] = evidence["task_trace"]
            statuses = [row["nominal_status"], *(s["status"] for s in row["samples"])]
            row["status"] = "ineligible" if "ineligible" in statuses else "eligible" if all(
                s == "eligible" for s in statuses) else "unknown"
            row["observed"] = 4 + sum(bool(s["task_trace"]) for s in row["samples"])
            eligible = [w for w, r in decision["designs"].items() if r["status"] == "eligible"]
            eligible.sort(key=lambda w: (baseline["nominal_identities"][w]["mass_kg"], w))
            decision.update(eligible=eligible, selected=next(iter(eligible), None))
    return dict(schema="daedalus.wall_coverage_update.v4", sources=dict((CONTROL, UPPER)),
                decisions=decisions, scope="One upper-wall original indicator added. Three upper cells and continuous tolerance remain unverified.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
