"""Apply illustrative isotropic outward stock offsets to archived all-pair CAD distances."""
import json
import math
from collections import Counter

from . import embodiment_arch_height_all_pairs as prior

SOURCE = ("embodiment-arch-height-all-pairs-v1.json",
          "a22680f0217daf870e4def260b335de483416b87491f5df935de374a585b6f93")
EXPANDED = frozenset(("base_column","forearm"))
GRID_UM = (0.,10.,20.,24.,24.8,24.9,25.,50.)
# Original CAD distances are rounded to eight decimal places in millimetres.
HALF_LAST_DIGIT_UM = 0.5e-5


def classify(gap_um, count, allowance_um):
    if (not math.isfinite(gap_um) or gap_um < 0 or not math.isfinite(allowance_um) or allowance_um < 0
            or type(count) is not int or count not in (0,1,2)):
        raise ValueError("Expected finite nonnegative gap and allowance, and 0–2 affected bodies")
    margin = gap_um - count * allowance_um
    if margin > HALF_LAST_DIGIT_UM:
        return "positive_gap"
    if margin < -HALF_LAST_DIGIT_UM:
        return "closed"
    return "rounding_unresolved"


def study():
    load = prior.height.baseline.local.base.fixed.load
    source = load(*SOURCE)
    rows = []
    for pose, pairs in source["poses"].items():
        for pair in pairs:
            stock = pair["candidate"]
            if stock["status"] != "positive_gap" or stock["common_volume_mm3"] != 0:
                raise ValueError("Expected separated candidate solids")
            gap = stock["distance_mm"] * 1000
            count = len(EXPANDED.intersection(pair["pair"]))
            rows.append(dict(pose_id=pose,pair=pair["pair"],baseline=pair["baseline"],candidate=stock,
                             affected_bodies=count,critical_radius_um=gap/count if count else None,
                             status_by_grid=[classify(gap,count,r) for r in GRID_UM]))
    summaries = []
    for i,r in enumerate(GRID_UM):
        counts = Counter(s["status_by_grid"][i] for s in rows)
        summaries.append(dict(allowance_um=r, counts=dict(counts)))
    critical = min(r["critical_radius_um"] for r in rows if r["affected_bodies"])
    limiting = [dict(pose_id=r["pose_id"],pair=r["pair"],critical_radius_um=r["critical_radius_um"],
                     reporting_precision_um=HALF_LAST_DIGIT_UM/r["affected_bodies"])
                for r in rows if r["critical_radius_um"] == critical]
    return dict(schema="daedalus.arch_stock_allowance.v1",source_sha256=SOURCE[1],
                source_lineage=source["sources"],design_sha256_by_parent=source["design_sha256_by_parent"],
                candidate_height_mm=source["candidate_height_mm"],baseline_height_mm=source["baseline_height_mm"],
                affected_bodies=sorted(EXPANDED),grid_um=list(GRID_UM),rows=rows,summary=summaries,
                limiting=limiting,first_tested_closure_um=next((s["allowance_um"] for s in summaries
                if s["counts"].get("closed",0)),None),
                scope="Equal-radius Euclidean ball dilation of each named solid at fixed sampled poses. "
                      "All ten pairs retained. Distance reduction before contact equals the sum of the two radii. "
                      "Reported precision addresses stored decimal rounding only. No offset CAD volumes, measured "
                      "tolerances, process distribution, swept motion, mounts, joints or hardware qualification.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
