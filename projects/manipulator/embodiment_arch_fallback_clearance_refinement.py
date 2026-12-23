"""Nested exact-stock sampling refinement for one archived fallback segment."""
import json

from . import embodiment_arch_fallback_stock_interiors as base

INTERVALS = (8, 16, 32, 64)


def study():
    grid = base.support.grid
    fixed = grid.fixed
    fallback = fixed.load(*base.SOURCE)
    route = fixed.load(*grid.base.stock.SOURCE)
    mapping = fixed.load(base.MAP, fallback["sources"][base.MAP])
    case, = (c for c in mapping["cases"] if c["design_sha256"] == fallback["design_sha256"]
             and c["pair_id"] == fallback["pair_id"])
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), case["forearm_change_m"])
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = case["height_mm"] / 1000
    if fixed.bc._digest(arm.model_dump(mode="json")) != fallback["design_sha256"]:
        raise ValueError("Fallback design lineage mismatch")
    q0, q1 = fallback["before"]["q_rad"], fallback["after"]["q_rad"]
    if fixed.bc._digest(q0) != fallback["before"]["q_sha256"] or fixed.bc._digest(q1) != fallback["after"]["q_sha256"]:
        raise ValueError("Fallback endpoint mismatch")

    kernel = grid.base.stock.cad.require_kernel()
    levels = []
    for intervals in INTERVALS:
        pairs_by_sample = []
        for i in range(intervals + 1):
            fraction = i / intervals
            q = [(1 - fraction) * a + fraction * b for a, b in zip(q0, q1, strict=True)]
            pairs = grid.approach.contacts(arm, q, kernel)
            nonadjacent = [p for p in pairs if not p["adjacent"]]
            if len(pairs) != 15 or len(nonadjacent) != 10:
                raise ValueError("Unexpected stock-pair coverage")
            pairs_by_sample.append((fraction, fixed.bc._digest(q), pairs))
        observations = [(u, qhash, p) for u, qhash, pairs in pairs_by_sample for p in pairs if not p["adjacent"]]
        witness = min(observations, key=lambda row: row[2]["distance_mm"])
        counts = {}
        for _, _, pair in observations:
            counts[pair["status"]] = counts.get(pair["status"], 0) + 1
        levels.append(dict(intervals=intervals, pose_count=intervals + 1,
                           pose_hashes=[row[1] for row in pairs_by_sample],
                           min_nonadjacent=dict(fraction=witness[0], q_sha256=witness[1], **witness[2]),
                           nonadjacent_status_counts=counts,
                           nonpositive_count=sum(status != "positive_gap" for status in counts for _ in range(counts[status]))))
    for previous, current in zip(levels, levels[1:]):
        fine_at_coarse = [q for i, q in enumerate(current["pose_hashes"]) if i % 2 == 0]
        if fine_at_coarse != previous["pose_hashes"]:
            raise ValueError("Refinement is not nested")
    return dict(schema="daedalus.arch_fallback_clearance_refinement.v1",
                sources=dict([base.SOURCE, base.support.PARENT, grid.base.stock.SOURCE,
                              (base.MAP, fallback["sources"][base.MAP])]),
                task=fallback["task"], pair_id=case["pair_id"], site=fallback["site"],
                target_m=fallback["target_m"], target_sha256=fallback["target_sha256"],
                design_sha256=fallback["design_sha256"], schedule=levels,
                scope="Nested untimed joint-linear exact-stock samples on one archived direct-IK fallback "
                      "segment. Ten nonadjacent hollow-stock pair distances per pose; all adjacent pairs are "
                      "excluded from the minimum. Refinement measures sampled convergence only and gives no "
                      "continuous-clearance, hardware, fixture, or executed-path guarantee.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
