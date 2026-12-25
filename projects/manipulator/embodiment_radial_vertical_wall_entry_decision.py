"""Select nondominated first-leg wall designs under three explicit inclusive scenario caps."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from optimization.multi_objective.pareto import non_dominated_mask

SOURCE = Path(__file__).resolve().parents[2] / "docs/physical_ai/embodiment-radial-vertical-wall-entry-transfer-v1.json"
SHA = "db3562afd4af7c9ec0fb5c22458ebcdbcc7eea41f388ddbd8319a743a18ac40b"
SITES = ("vertical_approach-01", "vertical_approach-02")
OBJECTIVES = ("mass_kg", "peak_stress_pa", "peak_applied_nm")
GATES = {"completed","displacement_m","stock","stress_pa","tracking","travel","unclipped"}


def numeric(value):
    return type(value) in (float,int) and math.isfinite(value) and value >= 0


def _screen(source, caps):
    if set(caps) != set(OBJECTIVES) or any(v is not None and not numeric(v) for v in caps.values()):
        raise ValueError("Scenario requires three finite nonnegative caps or nulls")
    sites = {row["task"]["demo_id"]:row for row in source["rows"]}
    if len(sites) != len(source["rows"]) or set(sites)-set(SITES):
        raise ValueError("Duplicate or unexpected placement")
    candidates = []
    for design in source["properties"]:
        beam = design["beam"]
        wall = str(beam["section"]["wall_thickness_m"] * 1000)
        failures, unknown, samples = [], [], []
        mass = beam.get("mass_kg")
        values = {"mass_kg":mass if numeric(mass) else None}
        if values["mass_kg"] is None:
            unknown.append("missing:mass_kg")
        for site in SITES:
            row = sites.get(site)
            run = row["by_wall_mm"].get(wall) if row else None
            if run is None:
                unknown.append(f"{site}:missing_run")
                continue
            gates = run.get("gates",{})
            failures.extend(f"{site}:{g}" for g in sorted(GATES) if gates.get(g) is False)
            unknown.extend(f"{site}:missing_{g}" for g in sorted(GATES) if type(gates.get(g)) is not bool)
            if run.get("passes") is False:
                failures.append(f"{site}:source_verdict")
            elif run.get("passes") is not True:
                unknown.append(f"{site}:missing_verdict")
            samples.append(dict(site=site,trace_sha256=run["trace_sha256"],references_sha256=row["references_sha256"],
                                **{k:run.get(k) for k in OBJECTIVES[1:]}))
        for key in OBJECTIVES[1:]:
            seen = [s[key] for s in samples if numeric(s[key])]
            values[key] = max(seen) if len(seen)==len(SITES) else None
            for s in samples:
                if not numeric(s[key]):
                    unknown.append(f"{s['site']}:missing_{key}")
                elif caps[key] is not None and s[key] > caps[key]:
                    failures.append(f"{s['site']}:{key}_over_cap")
        if numeric(mass) and caps["mass_kg"] is not None and mass > caps["mass_kg"]:
            failures.append("mass_kg_over_cap")
        unknown.extend(f"missing_cap:{k}" for k in OBJECTIVES if caps[k] is None)
        status = "infeasible" if failures else "unknown" if unknown else "feasible"
        candidates.append(dict(wall_mm=wall,design_sha256=design["design_sha256"],objectives=values,observations=samples,
                               status=status,failures=failures,unknown=unknown))
    if sorted(c["wall_mm"] for c in candidates) != ["3.5","4.0"]:
        raise ValueError("Mismatched design roster")
    feasible = [c for c in candidates if c["status"]=="feasible"]
    kept = non_dominated_mask([[c["objectives"][k] for k in OBJECTIVES] for c in feasible]) if feasible else []
    return dict(schema="daedalus.vertical_wall_entry_decision.v1", source_sha256=SHA, model_sha256=source["model_sha256"],
                required_sites=SITES, tasks=[sites[s]["task"] for s in SITES if s in sites], caps=caps, candidates=candidates,
                frontier_wall_mm=[c["wall_mm"] for c,k in zip(feasible,kept) if k],
                scope="Two required reused first-subgoal placements; worst observed stress and torque, forearm mass")


def audit(mass_kg=None, peak_stress_pa=None, peak_applied_nm=None, *, path=SOURCE):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Transfer archive hash mismatch")
    return _screen(json.loads(raw),dict(mass_kg=mass_kg,peak_stress_pa=peak_stress_pa,peak_applied_nm=peak_applied_nm))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in OBJECTIVES:
        parser.add_argument("--"+key.replace("_","-"),type=float)
    print(json.dumps(audit(**vars(parser.parse_args())),sort_keys=True,separators=(",",":"),allow_nan=False))
