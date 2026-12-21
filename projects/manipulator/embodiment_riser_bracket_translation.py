"""Offline minimax endpoint translation for each archived two-origin design."""
import json
import math

from .embodiment_transfer_fixture import load

SELECTOR = "embodiment-riser-bracket-selector-v1.json"
SELECTOR_SHA = "c4e2f2786c6ceeac5f2b631a9b0cc8761cfc0bdcf9acb6f2a1a0cc46de81fada"
FIXED = "embodiment-riser-bracket-fixed-geometry-v1.json"
DESIGNS = "embodiment-riser-bracket-designs-v1.json"
THIN = "embodiment-riser-bracket-phase-v1.json"
THICK = "embodiment-riser-bracket-wall-v1.json"
MATCHED = "embodiment-riser-bracket-wall-phase-v1.json"


def common_translation(pair):
    """Minimize max ||residual + shift|| over two observed base-frame residuals."""
    if len(pair) != 2 or any(len(v) != 3 or not all(map(math.isfinite, v)) for v in pair):
        raise ValueError("Expected two finite three-dimensional residuals")
    a, b = pair
    shift = [-(x + y) / 2 for x, y in zip(a, b)]
    return shift, math.dist(a, b) / 2


def study():
    selector = load(SELECTOR, SELECTOR_SHA)
    fixed = load(FIXED, selector["parent_sha256"])
    earlier = load(DESIGNS, selector["paired_design_archive_sha256"])
    hashes = {SELECTOR: SELECTOR_SHA, FIXED: selector["parent_sha256"],
              DESIGNS: selector["paired_design_archive_sha256"], **earlier["source_sha256"]}
    sources = {name: load(name, hashes[name]) for name in (THIN, THICK, MATCHED)}
    sources[FIXED] = fixed
    if any(s["command_sha256"] != selector["command_sha256"] for s in sources.values()):
        raise ValueError("Endpoint archives use different commands")
    paths = {"wall_594_estimator_592": [(THIN, "zero"), (THIN, "half")],
             "wall_596_estimator_592": [(FIXED, "thick_zero"), (THICK, "contrast")],
             "wall_596_estimator_596": [(MATCHED, "zero"), (MATCHED, "half")]}
    results = []
    for design in selector["designs"]:
        cases = sorted(design["phase_cases"], key=lambda r: r["velocity_phase"])
        if [c["velocity_phase"] for c in cases] != [0, .5]:
            raise ValueError("Missing origin")
        rows = []
        for case, (source, key) in zip(cases, paths[design["design"]], strict=True):
            outcome = sources[source][key]["outcome"]
            endpoint = outcome["rigid"]["endpoint"]
            v = endpoint["position_base_m"]
            if (case["pose_sha256"] != outcome["pose_sha256"] or endpoint["time_s"] != 4.
                    or not math.isclose(math.hypot(*v), case["terminal_position_m"], rel_tol=1e-14)
                    or endpoint["angle_rad"] != case["terminal_angle_rad"]):
                raise ValueError("Signed endpoint disagrees with frozen trajectory")
            rows.append(dict(source=source, source_key=key, pose_sha256=case["pose_sha256"],
                             velocity_phase=case["velocity_phase"], residual_base_um=[x*1e6 for x in v],
                             terminal_angle_mrad=endpoint["angle_rad"]*1e3))
        residuals = [r["residual_base_um"] for r in rows]
        shift, lower = common_translation(residuals)
        for row in rows:
            row["translated_residual_base_um"] = [x+y for x, y in zip(row["residual_base_um"], shift)]
        angle = max(r["terminal_angle_mrad"] for r in rows)
        def screen(position):
            reasons = list(design["failure_reasons"])
            if not design["eligible"]:
                reasons.append("archived_ineligible")
            if position > 50:
                reasons.append("position")
            if angle > 1:
                reasons.append("orientation")
            return dict(worst_position_um=position, worst_orientation_mrad=angle,
                        qualifies=not reasons, failure_reasons=reasons)
        results.append(dict(design=design["design"], origin_cases=rows, common_translation_base_um=shift,
                            minimax_lower_bound_um=lower, frozen=screen(max(math.hypot(*v) for v in residuals)),
                            translated=screen(max(math.hypot(*r["translated_residual_base_um"]) for r in rows))))
    return dict(schema="daedalus.riser_bracket_translation.v1", source_sha256=hashes,
                command_sha256=selector["command_sha256"], position_limit_um=50, orientation_limit_mrad=1,
                designs=results, scope="Offline fit on both 4 s endpoints of each design on one synthetic path. "
                "Residual is actual minus target. Add the reported base-frame shift to the actual tool endpoint. "
                "Half the separation bounds every common translation by the triangle inequality; the negative "
                "midpoint attains it. Orientation stays fixed. Archived feasibility describes the frozen traces. "
                "Closed-loop tracking, torque, dwell and structural response to a changed command remain untested.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
