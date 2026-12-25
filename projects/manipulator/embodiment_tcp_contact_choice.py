"""Discrete wall and contact-stroke duration choice from pinned mass and demand evidence."""
import json
import math

from . import embodiment_tcp_contact_duration as duration

SHA = "8867b2520e5ceab760720f59b88ad0f3decc8bfd50a7e80c00f8f09cb26d19b6"
ARCHIVE = duration.ARCHIVE.with_name("embodiment-tcp-contact-choice-v1.json")
OBJECTIVES = ("forearm_mass_kg","duration_ms","peak_shoulder_nm")
BUDGETS = {
    "mass_limited": dict(forearm_mass_kg=.35,peak_shoulder_nm=18.,peak_force_n=1.5),
    "shoulder_limited": dict(forearm_mass_kg=.36,peak_shoulder_nm=4.,peak_force_n=1.5),
}


def valid_number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def decision(rows, budget):
    if set(budget)!=set(BUDGETS["mass_limited"]) or any(not valid_number(v) for v in budget.values()):
        raise ValueError("Expected complete nonnegative finite limits")
    statuses = {}
    feasible = []
    for row in rows:
        name = row["id"]
        if name in statuses:
            raise ValueError("Duplicate candidate")
        failures,unknown = [],[]
        for key,limit in budget.items():
            value = row.get(key)
            if not valid_number(value):
                unknown.append(key)
            elif value>limit:
                failures.append(key)
        if not valid_number(row.get("duration_ms")) or row["duration_ms"] == 0:
            unknown.append("duration_ms")
        if row.get("travel_pass") is False:
            failures.append("travel")
        elif row.get("travel_pass") is not True:
            unknown.append("travel")
        if not failures and not unknown:
            feasible.append(row)
        statuses[name] = dict(status="failed" if failures else "unassessed" if unknown else "passed",
                              failed_limits=failures,missing=unknown)
    def dominates(a,b):
        return all(a[k]<=b[k] for k in OBJECTIVES) and any(a[k]<b[k] for k in OBJECTIVES)
    front = [r for r in feasible if not any(dominates(other,r) for other in feasible)]
    front.sort(key=lambda r:(r["duration_ms"],r["forearm_mass_kg"],r["peak_shoulder_nm"],r["id"]))
    return dict(limits=budget,statuses=statuses,frontier=[r["id"] for r in front],
                selected=front[0]["id"] if front else None)


def audit():
    passive = duration.motion.holding.passive
    pin = passive.wall.source.radial.previous.pinned
    prior = pin(duration.ARCHIVE,SHA)
    spring = pin(passive.ARCHIVE,prior["spring_source_sha256"])
    if prior["posture_sha256"]!=spring["q_sha256"] or set(prior["cases"])!=set(spring["cases"]):
        raise ValueError("Different posture or wall roster")
    rows = []
    for wall,runs in prior["cases"].items():
        part = spring["cases"][wall]
        if [r["duration_ms"] for r in runs]!=list(duration.DURATIONS_MS):
            raise ValueError("Incomplete duration roster")
        for run in runs:
            if run["design_sha256"]!=part["design_sha256"]:
                raise ValueError("Different mass and demand designs")
            rows.append(dict(id=f"{wall}mm-{run['duration_ms']}ms",design_sha256=part["design_sha256"],
                             wall_mm=wall,duration_ms=run["duration_ms"],forearm_mass_kg=part["forearm_mass_kg"],
                             peak_shoulder_nm=run["peak_shoulder_nm"],shoulder_witness_s=run["peak_time_s"],
                             peak_force_n=run["peak_force_n"],force_witness_s=run["peak_force_time_s"],
                             travel_pass=run["checks"]["travel"]))
    return dict(schema="daedalus.tcp_contact_choice.v1",duration_sha256=SHA,mass_source_sha256=prior["spring_source_sha256"],
                posture_sha256=prior["posture_sha256"],objectives_minimize=OBJECTIVES,candidates=rows,
                budgets={name:decision(rows,limits) for name,limits in BUDGETS.items()},
                other_joint_ratings=None,tracking=None,thermal_duty=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
