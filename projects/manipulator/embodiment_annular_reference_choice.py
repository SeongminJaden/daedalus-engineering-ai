"""Choose a forearm and reference for the registered simulated indexing movement."""
import json
import math

from . import embodiment_stratified_episode_export as io


SOURCES = {
    "embodiment-annular-station-index-v1.json": "8231c2199a9d3297ea724a1e71b11936ee1f5ede01d509739318ddb08cec0029",
    "embodiment-annular-arc-replay-v1.json": "81afe0cd0d95bb988ab609763ee944aa599dc7c085882dbda29640bfdb3ba333",
    "embodiment-annular-design-screen-v1.json": "81c943cd03e3e85836e2a92a04c72912d500c63fb024ff013f32a8cad678a887",
}
ARMS = ("125.462_mm", "145.462_mm")
REFERENCES = {"endpoint": 1, "segmented": 4}
GATES = {"completed", "displacement_m", "mass", "stock", "stress_budget",
         "stress_pa", "torque_budget", "tracking", "unclipped"}


def options(root=io.ROOT):
    station, arc, design = [io.read(root, name, sha) for name, sha in SOURCES.items()]
    if arc["plan"]["parent_plan_sha256"] != station["plan_sha256"]:
        raise ValueError("Station plan mismatch")
    result = {}
    for arm in ARMS:
        s, a = station["cases"][arm], arc["cases"][arm]
        if a["start"] != s["station_release"] or a["baseline_trace_sha256"] != s["index"]["run"]["trace_sha256"]:
            raise ValueError("Station release or control trace mismatch")
        for ref, count in REFERENCES.items():
            pieces = [s["index"]] if ref == "endpoint" else a["segments"]
            path = a["baseline" if ref == "endpoint" else "segmented"]
            state = a["start"]
            gates = []
            runs = []
            for piece in pieces:
                run = piece["run"]
                if run is None:
                    break
                trace = run["trace"]
                if io.digest(trace) != run["trace_sha256"] or any(trace[0][k] != state[k] for k in state):
                    raise ValueError("Broken trace or handoff")
                if set(piece["checks"]) != GATES:
                    raise ValueError("Unexpected gate roster")
                gates.extend(k for k, passed in piece["checks"].items() if not passed)
                state = {k: trace[-1][k] for k in state}
                runs.append(run)
            gates.extend(p["status"] for p in pieces if p.get("status") in ("ik_failed", "static_failed"))
            complete = len(runs) == count and sum(r["trace"][-1]["tick"] for r in runs) == 64
            info = design["cases"][arm]["design"]
            row = dict(arm_sha256=info["arm_sha256"], mass_kg=info["mass_kg"],
                       release_sha256=io.digest(a["start"]), trace_sha256=[r["trace_sha256"] for r in runs],
                       observed="failed" if gates else "passed" if complete else "unknown",
                       gate_failures=gates, torque_nm=None, stress_pa=None, endpoint_m=None, arc_m=None)
            if complete:
                if [p["tick"] for p in path["samples"]] != list(range(65)):
                    raise ValueError("Incomplete path sampling")
                row.update(torque_nm=max(r["peak_requested_nm"] for r in runs),
                           stress_pa=max(r["stress_pa"] for r in runs),
                           endpoint_m=runs[-1]["trace"][-1]["error_m"],
                           arc_m=max(p["arc_distance_m"] for p in path["samples"]))
            result[f"{arm}/{ref}"] = row
    return result


def finite_nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def choose(rows, *, torque_nm=3.70, stress_pa=92000., endpoint_m=.001, arc_m=None):
    """Apply index-phase caps and minimize mass then number of reference segments."""
    caps = dict(torque_nm=torque_nm, stress_pa=stress_pa, endpoint_m=endpoint_m)
    if arc_m is not None:
        caps["arc_m"] = arc_m
    if not all(finite_nonnegative(v) for v in caps.values()):
        raise ValueError("Caps must be finite and nonnegative")
    assessed, feasible = {}, []
    for arm in ARMS:
        for ref, count in REFERENCES.items():
            key = f"{arm}/{ref}"
            row = rows.get(key, {})
            margins = {k: cap-row[k] if finite_nonnegative(row.get(k)) else None
                       for k, cap in caps.items()}
            if row.get("observed") == "failed" or any(m is not None and m < 0 for m in margins.values()):
                status = "failed"
            elif (row.get("observed") != "passed" or None in margins.values()
                  or not finite_nonnegative(row.get("mass_kg"))):
                status = "unknown"
            else:
                status = "passed"
                feasible.append((row["mass_kg"], count, key))
            assessed[key] = dict(status=status, margins=margins)
    return dict(caps=caps, objective=["minimum observed feasible arm mass", "fewest reference segments", "option ID"],
                selected=min(feasible)[2] if feasible else None, options=assessed)


def report(root=io.ROOT):
    rows = options(root)
    scenarios = {"point_to_point": {}, "sampled_arc": {"arc_m": .0005},
                 "sampled_arc_torque_reserve": {"arc_m": .0005, "torque_nm": 3.46},
                 "sampled_arc_stress_reserve": {"arc_m": .0005, "stress_pa": 77500.}}
    return dict(schema="daedalus.annular-reference-choice.v1", sources=SOURCES, evidence=rows,
                decisions={k: choose(rows, **v) for k, v in scenarios.items()},
                scope="Reused simulated station 2, clockwise 30 degree index, 110 g at 64 ticks (2 s). "
                      "Caps cover the indexing phase after the verified station hold. Arc distance uses "
                      "65 controller samples. No continuous path or hardware qualification.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True, allow_nan=False))
