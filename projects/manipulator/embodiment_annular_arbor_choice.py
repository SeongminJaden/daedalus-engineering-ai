"""Choose one AK70 arm for two separately initialized, previously simulated tasks."""
import json

from . import embodiment_annular_reference_choice as index


io = index.io
ARBOR = ("embodiment-ak70-label-arbor-lengths-v1.json",
         "69c538ae8ef5d3a89684113648706cadd6eb1c15fd6e6a818a9e0f4409539c80")
STATION = "embodiment-annular-station-index-v1.json"
DESIGN = "embodiment-annular-design-screen-v1.json"
LABELS = {"125.462_mm": "shorter", "145.462_mm": "original"}


def evidence(root=io.ROOT):
    annular = index.options(root)
    station = io.read(root, STATION, index.SOURCES[STATION])
    designs = io.read(root, DESIGN, index.SOURCES[DESIGN])
    arbor = io.read(root, *ARBOR)
    plans = [d["plan"] for d in (station, arbor)]
    p, q = plans
    if (any(io.digest(d["plan"]) != d["plan_sha256"] for d in (station, arbor))
            or any(p[k] != q[k] for k in ("caps", "limits", "rates_hz", "payload_kg"))
            or p["ticks"][-1] != q["ticks"] or p["goal_m"] == q["goal_m"]):
        raise ValueError("Incompatible task protocols")
    rows = {}
    for arm, label in LABELS.items():
        record = arbor["cases"][label]
        start = record["start"]
        release = io.digest(start)
        design = designs["cases"][arm]["design"]
        if (record["design"] != design or release != q["releases"][label]
                or start != station["cases"][arm]["start"]):
            raise ValueError("Incompatible plant or commissioning release")
        row = dict(observed="unknown", source_status=record["status"], arm_sha256=design["arm_sha256"],
                   release_sha256=release, trace_sha256=None, torque_nm=None, stress_pa=None, endpoint_m=None)
        run = record["run"]
        if run is not None:
            trace = run["trace"]
            checks = record["checks"]
            if (set(checks) != index.GATES or io.digest(trace) != run["trace_sha256"]
                    or any(trace[0][k] != v for k, v in start.items())):
                raise ValueError("Invalid arbor trace")
            passed = all(checks.values())
            if passed != (record["status"] == "passed") or (passed and trace[-1]["tick"] != q["ticks"]):
                raise ValueError("Inconsistent arbor outcome")
            row.update(observed="passed" if passed else "failed", trace_sha256=run["trace_sha256"],
                       torque_nm=run["peak_requested_nm"], stress_pa=run["stress_pa"],
                       endpoint_m=trace[-1]["error_m"] if trace[-1]["tick"] == q["ticks"] else None)
        rows[arm] = row
    return dict(annular=annular, arbor=rows, plans={name: dict(goal_m=plan["goal_m"],
                policy_sha256=plan["policy_sha256"], plan_sha256=io.digest(plan),
                reference=reference) for name, plan, reference in (
                    ("annular", p, "single endpoint or four joint-space segments from station hold"),
                    ("arbor", q, "frozen radial command, single endpoint from commissioning release"))},
                common={k: p[k] for k in ("payload_kg", "rates_hz", "caps", "limits")})


def select(data, *, arbor_endpoint_m=.001, index_endpoint_m=.001, arc_m=None,
           torque_nm=3.70, stress_pa=92000.):
    caps = dict(torque_nm=torque_nm, stress_pa=stress_pa, endpoint_m=arbor_endpoint_m)
    if not index.finite_nonnegative(arbor_endpoint_m):
        raise ValueError("Invalid arbor endpoint limit")
    a = index.choose(data["annular"], endpoint_m=index_endpoint_m, arc_m=arc_m,
                     torque_nm=torque_nm, stress_pa=stress_pa)
    outcomes, eligible = {}, []
    for key, assessment in a["options"].items():
        arm, ref = key.split("/")
        row = data["arbor"].get(arm, {})
        margins = {k: cap-row[k] if index.finite_nonnegative(row.get(k)) else None for k, cap in caps.items()}
        if row.get("observed") == "failed" or any(v is not None and v < 0 for v in margins.values()):
            status = "failed"
        elif row.get("observed") != "passed" or None in margins.values():
            status = "unknown"
        else:
            status = "passed"
        states = (status, assessment["status"])
        joint = "failed" if "failed" in states else "unknown" if "unknown" in states else "passed"
        outcomes[key] = dict(annular=assessment, arbor=dict(status=status, margins=margins), joint=joint)
        if joint == "passed":
            eligible.append((data["annular"][key]["mass_kg"], index.REFERENCES[ref], key))
    return dict(annular_caps=a["caps"], arbor_caps=caps, objective=a["objective"], outcomes=outcomes,
                selected=min(eligible)[-1] if eligible else None)


def report(root=io.ROOT):
    data = evidence(root)
    scenarios = {"point_endpoints": {}, "arc_path": {"arc_m": .0005},
                 "arc_and_precise_arbor": {"arc_m": .0005, "arbor_endpoint_m": .00035},
                 "precise_pair_torque_reserve": {"arc_m": .0005, "arbor_endpoint_m": .00035, "torque_nm": 3.5}}
    return dict(schema="daedalus.annular-arbor-choice.v1", sources={**index.SOURCES, ARBOR[0]: ARBOR[1]},
                evidence=data, decisions={k: select(data, **v) for k, v in scenarios.items()},
                scope="Retrospective two-task selection at 110 g and 64 ticks per task movement. Shared "
                      "per-arm commissioning and simulator. Annular approach/hold uses original gates; caller "
                      "reserves apply to task movements. No transfer motion, fresh holdout or hardware result.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
