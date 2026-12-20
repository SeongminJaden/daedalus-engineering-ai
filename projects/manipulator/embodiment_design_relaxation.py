"""Find nondominated cap relaxations for infeasible v1 development design queries."""
import argparse
import json

from .embodiment_design_query import query

CAPS = {
    "forearm_mass_kg": "mass_cap_kg",
    "nominal_stiffness_nm_rad": "stiffness_cap_nm_rad",
    "worst_transfer_rms_m": "tracking_cap_m",
}


def dominates(first, second):
    """Compare absolute repaired caps for the same initial limits."""
    return all(a <= b for a,b in zip(first,second,strict=True)) and first != second


def relax(*, mass_cap_kg=None, stiffness_cap_nm_rad=None, tracking_cap_m=None):
    original = query(mass_cap_kg=mass_cap_kg,stiffness_cap_nm_rad=stiffness_cap_nm_rad,tracking_cap_m=tracking_cap_m)
    result = dict(schema="daedalus.embodiment_design_relaxation.v1",split=original["split"],
                  benchmark_sha256=original["benchmark_sha256"],original_limits=original["limits"],
                  original_selected=original["selected"],status="already_feasible" if original["selected"] else "relaxation_required",
                  evaluated_design_ids=[r["design_id"] for r in original["candidates"]],suggestions=[])
    if original["selected"]:
        return result

    supplied = [key for key,cap in original["limits"].items() if cap is not None]
    repairs = {}
    for row in original["candidates"]:
        target = tuple(max(original["limits"][key],row["actual"][key]) for key in supplied)
        repairs.setdefault(target,[]).append(row["design_id"])
    for target,ids in repairs.items():
        if any(dominates(other,target) for other in repairs):
            continue
        limits = dict(original["limits"])
        limits.update(zip(supplied,target,strict=True))
        replay = query(**{arg:limits[key] for key,arg in CAPS.items()})
        if not set(ids).issubset(replay["qualifying_designs"]):
            raise ValueError("Repaired limits failed forward replay")
        increases = {key:limits[key]-original["limits"][key] for key in supplied}
        result["suggestions"].append(dict(minimal_for_designs=ids,increases=increases,revised_limits=limits,
                                          qualifying_designs=replay["qualifying_designs"],selected=replay["selected"]))
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mass-cap-kg",type=float)
    p.add_argument("--stiffness-cap-nm-rad",type=float)
    p.add_argument("--tracking-cap-m",type=float)
    args=p.parse_args()
    try:
        print(json.dumps(relax(**vars(args)),indent=2,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        p.error(str(exc))
