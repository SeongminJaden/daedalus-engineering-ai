"""Update discrete wall coverage with the independently measured relay cell."""
import copy

from . import embodiment_lower_wall_relay as lower

coverage, split = lower.coverage, lower.coverage.split
PRIOR = lower.CONTROL
RELAY = ("embodiment-lower-wall-relay-v1.json",
         "77728440c7100f2f06aa69576f368329138d4160ebebb063e3d77bcc14c5d84c")


def update(prior, relay, yaw=None, yaw_relay=None):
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
    cells = {(-10, "original_relay"): evidence}
    if yaw is not None:
        task = yaw["result"]
        run, assessment = task["run"], task["assessment"]
        if (yaw["sources"].get(RELAY[0]) != RELAY[1] or yaw["sources"].get(lower.LOW[0]) != lower.LOW[1]
                or yaw["identity"] != sample["identity"] or yaw["task_protocol"]["identity"] != sample["identity"]
                or yaw["task_protocol"]["payload_kg"] != .15
                or yaw["release"] is None or split.digest(yaw["release"]) != yaw["release_sha256"]
                or yaw["release_sha256"] == sample["release_sha256"]):
            raise ValueError("Unmatched yaw-wall release")
        if run is None:
            if assessment["metrics"] is not None or assessment["trace_sha256"] is not None:
                raise ValueError("Fabricated yaw-wall evidence")
            observed = dict(metrics={}, passed=None, action=None, task_trace=None)
        else:
            if (run["ticks"] != 64 or split.digest(run["trace"]) != assessment["trace_sha256"]
                    or any(run["trace"][0][k] != v for k, v in yaw["release"].items())
                    or assessment["goal_m"] != yaw["task_protocol"]["goal_m"]):
                raise ValueError("Changed yaw-wall trace")
            observed = dict(metrics=dict(assessment["metrics"], mass_kg=sample["identity"]["mass_kg"], task_s=2.),
                            passed=assessment["passed"], action="issued", task_trace=assessment["trace_sha256"])
        cells[(-10, "yaw_indicator")] = observed
    if yaw_relay is not None:
        if yaw is None:
            raise ValueError("Yaw indicator release required")
        task = yaw_relay["result"]
        registration = yaw_relay["registration"]
        run, assessment = task["run"], task["assessment"]
        if (yaw_relay["sources"].get(YAW[0]) != YAW[1] or yaw_relay["offset_um"] != -10
                or task["start"] != dict(identity=sample["identity"], release_sha256=yaw["release_sha256"])
                or yaw_relay["commission"] != [yaw["phases"][k]["run"]["trace_sha256"] for k in ("movement", "hold")]
                or split.digest(registration["body"]) != registration["sha256"]
                or registration["body"]["starts"] != [task["start"]]
                or yaw_relay["goal_m"] != relay["goal_m"]):
            raise ValueError("Unmatched yaw-wall relay")
        if run is None:
            if assessment["metrics"] is not None or assessment["trace_sha256"] is not None:
                raise ValueError("Fabricated yaw-relay evidence")
            observed = dict(metrics={}, passed=None, action=None, task_trace=None)
        else:
            if (run["ticks"] != 64 or split.digest(run["trace"]) != assessment["trace_sha256"]
                    or any(run["trace"][0][k] != v for k, v in yaw["release"].items())
                    or assessment["goal_m"] != yaw_relay["goal_m"]):
                raise ValueError("Changed yaw-relay trace")
            observed = dict(metrics=dict(assessment["metrics"], mass_kg=sample["identity"]["mass_kg"], task_s=2.),
                            passed=assessment["passed"], action="issued", task_trace=assessment["trace_sha256"])
        cells[(-10, "yaw_relay")] = observed
    decisions = copy.deepcopy(prior["decisions"])
    for context, requirements in decisions.items():
        for requirement, decision in requirements.items():
            row = decision["designs"]["3.60"]
            for offset in row["samples"]:
                key = (offset["offset_um"], offset["cell"])
                if key not in cells:
                    continue
                offset.update(split.verdict(cells[key], prior["caps"][context]))
                offset["task_trace"] = cells[key]["task_trace"]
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


YAW = ("embodiment-lower-wall-yaw-indicator-v1.json",
       "fa0762415897adcfbc95c71ffb53d7b63281d679ab810061efb916129c996c56")
YAW_RELAY = ("embodiment-lower-wall-yaw-relay-v1.json",
             "b23c7758c5568b606a72d245ce1b4bccf2ac41c727598fc9ba9b433e1c3dc1c9")


def audit_with_yaw():
    prior, relay, yaw = map(lower.io.pinned, (PRIOR, RELAY, YAW))
    low = lower.io.pinned(lower.LOW)
    if yaw["task_protocol"] != low["task_protocol"]:
        raise ValueError("Changed indicator protocol")
    return dict(schema="daedalus.wall_coverage_update.v2", sources=dict((PRIOR, RELAY, YAW)),
                decisions=update(prior, relay, yaw),
                scope="Adds the discrete lower-wall original relay and yaw indicator. "
                      "The lower-wall yaw relay and all upper-wall cells remain unobserved.")


def audit_all():
    prior, relay, yaw, yaw_relay = map(lower.io.pinned, (PRIOR, RELAY, YAW, YAW_RELAY))
    return dict(schema="daedalus.wall_coverage_update.v3", sources=dict((PRIOR, RELAY, YAW, YAW_RELAY)),
                decisions=update(prior, relay, yaw, yaw_relay),
                scope="The four nominal and four lower-wall cells for 3.60 mm are observed. "
                      "Upper-wall cells and continuous tolerance remain unverified.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--with-yaw", action="store_true")
    group.add_argument("--all", action="store_true")
    args = parser.parse_args()
    print(lower.io.io.prior.encoded(audit_all() if args.all else audit_with_yaw() if args.with_yaw else audit()), end="")
