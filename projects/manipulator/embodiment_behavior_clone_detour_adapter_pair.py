"""Paired U-channel adapter blank, bore and hardware mass screen."""
import json

from . import embodiment_behavior_clone_detour_adapter_budget as budget

SOURCE = ("embodiment-behavior-clone-detour-adapter-budget-v1.json",
          "e8255c59a9718ef6d5e65ae0d97f47c85c27c044ea3de597d48466e7988c0c17")
# Width, height and uniform channel wall, in millimetres. Same cross-section at both ends.
PROFILES = ((56., 18., 1.5), (66., 18., 2.3), (56., 24., 3.))
ENGAGEMENT_MM = 12.
SIDE_GAP_MM = .25
SETS_PER_END = 2
SET_MASS_G = 3.


def assess(candidate, stock, profile, density):
    width, height, thickness = profile
    if not (0 < 2 * thickness < width and thickness < height):
        raise ValueError("Channel needs positive clear width and height")
    area = width * thickness + 2 * thickness * (height - thickness)
    lengths = [stock[k]["trim_mm"] + ENGAGEMENT_MM for k in ("elbow", "wrist")]
    body_masses = [area * length * density * 1e-6 for length in lengths]
    hardware = 2 * SETS_PER_END * SET_MASS_G
    added = sum(body_masses) + hardware
    gap_between_inserts = candidate["remaining_length_mm"] - 2 * ENGAGEMENT_MM
    checks = {}
    for key, case in candidate["cases"].items():
        outer_width, outer_height, _ = candidate["dimensions_mm"]
        bore_w = outer_width - 2 * case["wall_mm"]
        bore_h = outer_height - 2 * case["wall_mm"]
        # Flat web sits on inner wall. Side gap applies at each side and above the channel.
        margins = dict(mass_g=case["combined_allowance_g"] - added,
                       side_clearance_mm=(bore_w - width) / 2 - SIDE_GAP_MM,
                       top_clearance_mm=bore_h - height - SIDE_GAP_MM,
                       axial_clearance_mm=gap_between_inserts)
        checks[key] = dict(bore_mm=[bore_w, bore_h], margins=margins,
                           assembled_mass_g=case["trimmed_tube_mass_g"] + added,
                           failed=[name for name, value in margins.items() if value < 0])
    return dict(channel_width_height_wall_mm=profile, elbow_wrist_lengths_mm=lengths,
                elbow_wrist_body_masses_g=body_masses, fastener_mass_g=hardware,
                combined_added_mass_g=added, cases=checks, passes_all=all(not r["failed"] for r in checks.values()))


def study():
    fb = budget.prior.fb
    source = fb.dynamics.load(*SOURCE)
    setback = fb.dynamics.load(*budget.SETBACK)
    if source["setback_source_sha256"] != budget.SETBACK[1]:
        raise ValueError("Setback lineage mismatch")
    stocks = {x["design_sha256"]: x for x in setback["designs"] if "design_sha256" in x}
    rows = []
    for candidate in source["candidates"]:
        stock = stocks.pop(candidate["design_sha256"])
        if stock["dimensions_mm"] != candidate["dimensions_mm"]:
            raise ValueError("Inconsistent dimensions")
        rows.append(dict(dimensions_mm=candidate["dimensions_mm"], design_sha256=candidate["design_sha256"],
                         profiles=[assess(candidate, stock["result"], list(profile), source["density_kg_m3"])
                                   for profile in PROFILES]))
    if stocks:
        raise ValueError("Missing candidate")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_adapter_pair.v1", budget_source_sha256=SOURCE[1],
        setback_source_sha256=budget.SETBACK[1], density_kg_m3=source["density_kg_m3"], cap_g=source["cap_g"],
        engagement_per_end_mm=ENGAGEMENT_MM, required_side_and_top_clearance_mm=SIDE_GAP_MM,
        synthetic_fastener_sets_per_end=SETS_PER_END, assumed_mass_per_set_g=SET_MASS_G, candidates=rows,
        scope="Two constant-section rectangular U-channel blanks, base against an inside flat, centered across width. "
        "Each spans its setback to the original end plane plus an illustrative 12 mm insertion. Gross solid area "
        "includes future holes; one assumed 3 g screw/nut/washer set for tube and one for joint at each end. "
        "Fit checks cover ideal sharp-corner channel blanks only. Fastener protrusion, hole patterns, joint engagement, "
        "corner radii, tool access, assembled swept clearance, stiffness, strength and motion remain unverified. "
        "Only tube wall varies. Hardware masses and engagement lengths require physical confirmation."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
