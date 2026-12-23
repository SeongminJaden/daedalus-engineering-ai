"""Hollow stock B-rep samples on one archived direct-IK fallback joint segment."""
import json

from . import embodiment_arch_probe_support_map as support

SOURCE = ("embodiment-arch-probe-active-fallback-v1.json",
          "7918464c6f33c2dc121fe5454d722f1833d04b97bee1c88f2d1d69314623bf54")
MAP = "embodiment-arch-probe-support-map-v1.json"
INTERVALS = 8


def study():
    grid = support.grid
    fixed = grid.fixed
    fallback = fixed.load(*SOURCE)
    sources = dict([SOURCE, support.PARENT, grid.base.stock.SOURCE])
    sources[MAP] = fallback["sources"][MAP]
    route = fixed.load(*grid.base.stock.SOURCE)
    mapping = fixed.load(MAP, sources[MAP])
    previous = fixed.load(*support.PARENT)

    def matching_case(archive):
        case, = (row for row in archive["cases"] if row["design_sha256"] == fallback["design_sha256"]
                 and row["pair_id"] == fallback["pair_id"])
        return case

    case = matching_case(mapping)
    start = matching_case(previous)
    site, = (item for item in case["sites"] if item["name"] == fallback["site"])
    q0, q1 = [fallback[key]["q_rad"] for key in ("before", "after")]
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), case["forearm_change_m"])
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = case["height_mm"] / 1000
    if (mapping["task"] != fallback["task"] or mapping["sources"][support.PARENT[0]] != support.PARENT[1]
            or fallback["sources"][grid.base.stock.SOURCE[0]] != grid.base.stock.SOURCE[1]
            or fixed.bc._digest(arm.model_dump(mode="json")) != fallback["design_sha256"]
            or fixed.bc._digest(q0) != start["seed_sha256"] or start["seed_sha256"] != fallback["before"]["q_sha256"]
            or fixed.bc._digest(q1) != fallback["after"]["q_sha256"] or q1 != site["direct_ik"]["retarget_q_rad"]
            or site["target_sha256"] != fallback["target_sha256"] or fallback["policy_command"] is not None):
        raise ValueError("Fallback, target, seed or geometry differs from the registered source")

    samples = []
    kernel = grid.base.stock.cad.require_kernel()
    for i in range(INTERVALS + 1):
        u = i / INTERVALS
        q = [(1 - u) * a + u * b for a, b in zip(q0, q1, strict=True)]
        pairs = grid.approach.contacts(arm, q, kernel)
        samples.append(dict(fraction=u, q_rad=q, q_sha256=fixed.bc._digest(q), pairs=pairs))
    if samples[0]["pairs"] != start["seed_stock_pairs"] or samples[-1]["pairs"] != site["direct_stock"]["pairs"]:
        raise ValueError("Sampled endpoint solids differ from the archived contact checks")
    nonadjacent = [(row["fraction"], p) for row in samples for p in row["pairs"] if not p["adjacent"]]
    worst = min(nonadjacent, key=lambda entry: entry[1]["distance_mm"])
    persistent = []
    for pair in samples[0]["pairs"]:
        matches = [p for row in samples for p in row["pairs"] if p["pair"] == pair["pair"]]
        if all(p["status"] == "positive_material_overlap" for p in matches):
            volumes = [p["common_volume_mm3"] for p in matches]
            persistent.append(dict(pair=pair["pair"], adjacent=pair["adjacent"], min_mm3=min(volumes), max_mm3=max(volumes)))
    return dict(schema="daedalus.arch_fallback_stock_interiors.v1", sources=sources, task=fallback["task"],
                pair_id=case["pair_id"], site=fallback["site"], target_m=fallback["target_m"],
                target_sha256=fallback["target_sha256"], design_sha256=case["design_sha256"],
                policy_contract_sha256=fallback["policy_contract_sha256"], mode=fallback["mode"],
                intervals=INTERVALS, samples=samples, min_nonadjacent=dict(fraction=worst[0], **worst[1]),
                nonadjacent_nonpositive_count=sum(p["status"] != "positive_gap" for _, p in nonadjacent),
                overlaps_at_every_sample=persistent,
                scope="Nine untimed joint-linear poses from abstention seed to direct IK. Six hollow link stocks; "
                      "adjacency follows assembly joints. Inter-sample motion, joint hardware, mounts, fixtures, "
                      "and controller execution are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
