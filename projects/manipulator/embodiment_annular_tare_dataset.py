"""Paired calibration-resolution outcomes by build and identical stationary sensor bias."""
import json
from decimal import Decimal

from . import embodiment_annular_tare_summary as summary

fine = summary.fine
sensor = fine.transfer.sensor
w = fine.witness
SOURCE = ("embodiment-annular-tare-summary-v1.json",
          "d1651b4e272107f6552f4d7a52b84941d7313224771ab79825053caad48c792c")
STEPS = (Decimal(".005"), Decimal(".002"))


def paired_cells(preload):
    cuts = sorted({Decimal(c["bias_nm"]) for step in STEPS for c in sensor.partition(preload, step)
                   if c["kind"] == "boundary"})
    cells = []
    for i, a in enumerate(cuts):
        for kind, b in [("point", a)] + ([("open_interval", cuts[i + 1])] if i + 1 < len(cuts) else []):
            bias = (a + b) / 2
            cells.append(dict(kind=kind, bounds_nm=[str(a), str(b)], witness_bias_nm=str(bias),
                              readings=[sensor.counts(preload, bias, step) for step in STEPS]))
    return cells


def outcome(passed, ticks, rms, arc, trace_ids, phases, source):
    if not trace_ids or (ticks != 192 and rms is not None) or (passed and (ticks != 192 or rms is None)):
        raise ValueError("Incomplete outcome")
    return dict(passed=passed, observed_ticks=ticks, six_second_rms_nm=rms, max_sampled_arc_m=arc,
                trace_sha256=trace_ids, phase_status=phases, source_sha256=source)


def report(root=w.io.ROOT):
    refs = (SOURCE, fine.SOURCE, w.drift.REPEAT, w.repeat.returning.SOURCE, w.repeat.SOURCE)
    verified, coarse, high, route, returned = [w.io.read(root, *ref) for ref in refs]
    if (verified["sources"][fine.SOURCE[0]] != fine.SOURCE[1] or coarse["sources"][refs[2][0]] != refs[2][1]
            or high["sources"][refs[3][0]] != refs[3][1] or high["sources"][refs[4][0]] != refs[4][1] or high["design"] != coarse["design"]
            or coarse["start_sha256"] != route["start_sha256"]
            or any(verified[k] != coarse[k] for k in ("start_sha256", "design", "limits", "caps", "nominal_spring",
                                                      "payload_kg", "bias_range_nm", "arc_cap_m", "shoulder_rms_cap_nm"))
            or high["task_caps"] != verified["caps"] or high["build_factors"] != [1.05, .95]
            or route["build_factors"] != high["build_factors"] or coarse["plant_factors"] != [.95, 1.05]):
        raise ValueError("Incompatible source cohort")
    episodes = {}
    for c in verified["cases"]:
        traces = [r["trace_sha256"] for phase in summary.PHASES for r in (c["phases"][phase]["runs"] or [])
                  if "trace_sha256" in r]
        key = "/".join((c["build"], "0.002", c["estimate_nm"]))
        if key in episodes:
            raise ValueError("Duplicate fine episode")
        episodes[key] = outcome(c["passed"], c["observed_ticks"], c["six_second_rms_nm"], c["max_sampled_arc_m"],
                                traces, {p: c["phases"][p]["status"] for p in summary.PHASES}, c["checkpoint_sha256"])
    for estimate, c in coarse["cases"].items():
        phases = c["phases"]
        rows = [s for p in ("first_index", "second_index") for s in phases[p].get("segments", []) if s["run"]]
        runs = [s["run"] for s in phases["first_index"]["segments"] if s["run"]]
        if phases["return"].get("run"):
            runs.append(phases["return"]["run"])
        runs.extend(s["run"] for s in phases["second_index"].get("segments", []) if s["run"])
        episodes["low_preload/0.005/" + estimate] = outcome(c["passed"], c["observed_ticks"], c["six_second_rms_nm"],
            max(s["max_sampled_arc_m"] for s in rows), [r["trace_sha256"] for r in runs],
            {p: phases[p]["status"] for p in summary.PHASES}, fine.SOURCE[1])
    for estimate, c in high["cases"].items():
        first = route["cases"][estimate]
        back = returned["cases"][estimate]
        before = c["prerequisite_trace_ids"]
        if (len(before) != 5 or before[:2] != first["reused_prefix_trace_sha256"]
                or before[2:4] != [s["run"]["trace_sha256"] for s in first["suffix"]]
                or before[-1] != back["run"]["trace_sha256"] or back["terminal"] != c["start"]
                or back["status"] != "passed" or not first["full_index_pass"]):
            raise ValueError("Invalid coarse prefix")
        last = [s["run"] for s in c["segments"] if s["run"]]
        episodes["high_preload/0.005/" + estimate] = outcome(c["status"] == "passed",
            first["observed_ticks"] + 64 + sum(r["trace"][-1]["tick"] for r in last), c["six_second_rms_nm"],
            max(first["observed_path"]["max_arc_distance_m"], c["observed_second_index_path"]["max_arc_distance_m"]),
            before + [r["trace_sha256"] for r in last],
            {"first_index": "passed", "return": back["status"], "second_index": c["status"]}, refs[2][1])

    pairs = []
    used = set()
    for build, factors in (("high_preload", high["build_factors"]), ("low_preload", coarse["plant_factors"])):
        preload = Decimal(str(verified["nominal_spring"][0])) * Decimal(str(factors[0]))
        for cell in paired_cells(preload):
            ids = [f"{build}/{step}/{r['estimate_nm']}" for step, r in zip(STEPS, cell["readings"], strict=True)]
            used.update(ids)
            pairs.append(dict(**cell, build=build, factors=factors, episode_ids=ids))
    if used != set(episodes):
        raise ValueError("Unmatched outcome roster")
    return dict(schema="daedalus.embodiment.annular-tare-paired.v1", sources=dict(refs),
                evaluation_group="station-index-return-repeat/shared-release", split="reused_simulation_evaluation_only",
                design=verified["design"], start_sha256=verified["start_sha256"], caps=verified["caps"],
                limits=verified["limits"], arc_cap_m=verified["arc_cap_m"], shoulder_rms_cap_nm=verified["shoulder_rms_cap_nm"],
                payload_kg=verified["payload_kg"], nominal_spring=verified["nominal_spring"], step_order_nm=list(map(str, STEPS)),
                episodes=episodes, pairs=pairs, scope="Each pair shares its build, release, route and bias. Open "
                "intervals exclude both endpoints. Cells reuse episodes and carry no probability weights.")


def validate(dataset, root=w.io.ROOT):
    if fine.encode(dataset) != fine.encode(report(root)):
        raise ValueError("Dataset differs from source-bound paired outcomes")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
