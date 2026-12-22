"""Compare bench-transfer beam peaks at the same reachable Cartesian goal sites."""
import json

from . import embodiment_heldout_forearm_cad as cad
from . import embodiment_heldout_policy_pareto as pareto

METRICS = ("extreme_root_normal_stress_pa", "tip_transverse_deflection_m")


def shared_sites(cases):
    """Intersect accepted site IDs only after verifying every design saw the same goals."""
    reference = None
    shared = None
    for case in cases:
        rows = case["sites"]
        goals = {r["sample"]: r["goal_m"] for r in rows}
        if len(rows) != len(goals) or (reference is not None and goals != reference):
            raise ValueError("Duplicate or mismatched registered goal roster")
        reference = goals
        passed = {r["sample"] for r in rows if r["response"] is not None}
        shared = passed if shared is None else shared & passed
    return sorted(shared or ())


def peaks(rows):
    return {key:max(r["response"][key] for r in rows) if rows else None for key in METRICS}


def study():
    frontier = cad.load(*cad.PARETO)
    beam = cad.load(*pareto.SOURCE)
    ik = cad.load(*pareto.structure.SOURCE)
    policies = {}
    for name in ("teacher", "clone"):
        cases = []
        for design in frontier["candidates"]:
            section, = (s for s in beam["cases"] if cad._digest(s) == design["section_case_sha256"])
            parent, = (p for p in ik["cases"] if cad._digest(p) == design["retarget_case_sha256"])
            goals = {r["sample"]:r for r in parent["policies"][name]["samples"]}
            sites = []
            for row in section["rows"]:
                if row["policy"] != name:
                    continue
                src = goals[row["sample"]]
                if row["parent_row_sha256"] != cad._digest(src) or src["passes"] != (row["static_response"] is not None):
                    raise ValueError("Unmatched source pose or structural assessment")
                sites.append(dict(sample=row["sample"], goal_m=src["goal_m"], pose_sha256=row["pose_sha256"],
                                  status=row["ik_status"], response={k:row["static_response"][k] for k in METRICS}
                                  if row["accepted"] else None))
            cases.append(dict(design_sha256=design["design_sha256"], length_m=design["length_m"],
                              wall_mm=design["wall_mm"], sites=sites))
        common = shared_sites(cases)
        for case in cases:
            case["common_peaks"] = peaks([r for r in case["sites"] if r["sample"] in common])
            case["all_accepted_peaks"] = peaks([r for r in case["sites"] if r["response"] is not None])
        policies[name] = dict(common_samples=common, cases=cases)
    return dict(schema="daedalus.heldout_common_sites.v1", pareto_sha256=cad.PARETO[1],
                structural_sha256=pareto.SOURCE[1], retarget_sha256=pareto.structure.SOURCE[1],
                split=frontier["split"], trajectory_group_id=frontier["trajectory_group_id"],
                payload_kg=beam["payload_kg"], policies=policies,
                scope="Exploratory static 250 g load comparison on reused synthetic held-out goals. "
                      "Each design and policy retains its own solved joint poses. No strength threshold or motion.")


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
