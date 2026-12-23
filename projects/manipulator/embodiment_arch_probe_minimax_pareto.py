"""Paired worst/mean objective audit for archived five-scale local minimax states."""
import hashlib
import json
from pathlib import Path

SOURCE = ("embodiment-arch-probe-minimax-v1.json",
          "286c90cc993d2f11800b2ec844a494230912e45d406324bad4861e299b0e15e7")
ROOT = Path(__file__).resolve().parents[2]


def dominates(a, b):
    """True when a is no worse on both objectives and strictly better on one."""
    return (a["worst_m"] <= b["worst_m"] and a["mean_m"] <= b["mean_m"] and
            (a["worst_m"] < b["worst_m"] or a["mean_m"] < b["mean_m"]))


def metrics(errors):
    return {"worst_m": max(errors), "mean_m": sum(errors) / len(errors)}


def study():
    path = ROOT / "docs/physical_ai" / SOURCE[0]
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE[1]:
        raise ValueError("Minimax source archive digest mismatch")
    source = json.loads(raw)
    records = []
    counts = {"minimax_dominates": 0, "nominal_dominates": 0, "tradeoff": 0, "equal": 0}
    for row in source["rows"]:
        for design in row["designs"]:
            for method, state in design["states"].items():
                nominal = metrics(state["comparison"]["optimized"]["errors_m"])
                minimax = metrics(state["final"]["errors_m"])
                if dominates(minimax, nominal):
                    relation = "minimax_dominates"
                elif dominates(nominal, minimax):
                    relation = "nominal_dominates"
                elif nominal == minimax:
                    relation = "equal"
                else:
                    relation = "tradeoff"
                counts[relation] += 1
                records.append({"endpoint_id": row["pair_id"], "design_sha256": design["design_sha256"],
                                "wall_mm": design["wall_mm"], "method": method,
                                "nominal": nominal, "minimax": minimax, "relation": relation})
    return {"schema": "daedalus.arch_probe_minimax_pareto.v1", "source": SOURCE,
            "scales": source["scales"], "counts": counts,
            "mean_of_endpoint_means_m": {
                "nominal": sum(r["nominal"]["mean_m"] for r in records) / len(records),
                "minimax": sum(r["minimax"]["mean_m"] for r in records) / len(records)},
            "largest_endpoint_peak_m": {
                "nominal": max(r["nominal"]["worst_m"] for r in records),
                "minimax": max(r["minimax"]["worst_m"] for r in records)},
            "rows": records,
            "scope": "Paired two-objective audit of archived static five-scale candidates only. It does not fit a new weighted controller, establish continuous-load behavior, policy adaptation, dynamics, collision or hardware feasibility."}


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
