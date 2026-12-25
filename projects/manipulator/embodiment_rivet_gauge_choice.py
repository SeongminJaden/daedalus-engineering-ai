"""Screen a fixed inward wall grid by mass, choose on latch/clip, then score rivet."""
import json
import math

from . import embodiment_rivet_loaded_commission as loaded

ring = loaded.ring
source = loaded.source
pin = source.radial.previous.pinned
ARCHIVE = loaded.ARCHIVE.with_name("embodiment-rivet-gauge-choice-v1.json")
DEV_SHA = "2a824e3964e7e11c8591a46c5671260ecd472f5667564cde1d793d154078f380"
LOADED_SHA = "bcf0c8f6252d7bb415bfefca7333e676997febe7b5e7c3501c6cd9daab2813c2"
PRECEDENT_SHA = "7fb401b95e42c5b7f3954daef242927a66489dad2c1370aec3257c3747b46edd"
WALLS = ("3.5", "4.0", "4.5")
MASS_CAP = 0.36
STRESS_CAP = 87000.0


def select(development, properties, identities):
    rows = {}
    for wall in WALLS:
        prop = properties[wall]
        mass = prop["beam"]["mass_kg"]
        evidence = None
        if mass > MASS_CAP:
            status = "over_mass"
        else:
            evidence = development["rows"].get(wall + "/fixed_gain")
            if not evidence or set(evidence) != {"latch", "clip"}:
                status = "missing_development"
            else:
                if prop["design_sha256"] != identities[wall]:
                    raise ValueError("Development geometry mismatch")
                for result in evidence.values():
                    if result["mass_kg"] != mass:
                        raise ValueError("Development mass mismatch")
                status = "eligible" if all(result["eligible"] for result in evidence.values()) else "failed_development"
        rows[wall] = dict(mass_kg=mass, design_sha256=prop["design_sha256"], status=status,
                          development=evidence)
    eligible = [wall for wall in WALLS if rows[wall]["status"] == "eligible"]
    return rows, min(eligible, key=lambda w: (rows[w]["mass_kg"], float(w)), default=None)


def audit():
    dev = pin(ring.ARCHIVE, DEV_SHA)
    bracket = pin(ring.br.ARCHIVE, dev["parent_sha256"])
    clip = pin(ring.prior.ARCHIVE, bracket["parent_sha256"])
    latch = pin(ring.parent.ARCHIVE, clip["parent_sha256"])
    development = ring.development(latch, clip, bracket)
    if (source.digest(development) != dev["development_sha256"] or
            (development["forearm_mass_limit_kg"], development["stress_limit_pa"]) != (MASS_CAP, STRESS_CAP)):
        raise ValueError("Development evidence or budgets changed")
    arm = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    geometry = source.transfer.wall
    props = {w: geometry.properties(geometry.section_arm(arm, (40, 80, float(w)))) for w in WALLS}
    precedent = pin(ARCHIVE.with_name("embodiment-arch-preparation-wall-v1.json"), PRECEDENT_SHA)
    beam = precedent["cases"]["short"]["revised"]["beam"]
    if beam["section"]["wall_thickness_m"] != .0045 or beam["material_id"] != props["4.5"]["beam"]["material_id"]:
        raise ValueError("Different thick-wall modeling precedent")
    ids = {w: c["design_sha256"] for w, c in bracket["cases"].items()}
    grid, chosen = select(development, props, ids)
    # A = 2t(W+H)-4t², dimensions in metres. Only the smaller physical root applies.
    length = props["4.0"]["beam"]["length_m"]
    density = 2700.
    max_wall_mm = 1000 * (.120 - math.sqrt(.120**2 - 4*MASS_CAP/(length*density))) / 4
    sealed = source.digest(dict(grid=grid, chosen=chosen, development_sha256=dev["development_sha256"]))
    evaluation = None
    if chosen is not None:
        validation = pin(loaded.ARCHIVE, LOADED_SHA)
        case = validation["cases"][chosen]
        if (case["design_sha256"] != grid[chosen]["design_sha256"] or
                validation["policy_sha256"] != dev["policy_sha256"] or validation["payload_kg"] != .150 or
                validation["forearm_mass_limit_kg"] != MASS_CAP or validation["route_stress_budget_pa"] != STRESS_CAP or
                validation["kp_kd"] != [[36, 12], [64, 16]] or validation["limits"] != dev["limits"]):
            raise ValueError("Commissioned evaluation protocol mismatch")
        if case["release"] is not None and source.digest(case["release"]) != case["release_sha256"]:
            raise ValueError("Release identity mismatch")
        evaluation = dict(wall_mm=chosen, payload_kg=.150, release_sha256=case["release_sha256"],
                          goal_sha256=source.digest(validation["goals"]), leg_status=[r["status"] for r in case["legs"]],
                          evidence=case["route_evidence"], evaluation_sha256=LOADED_SHA)
    return dict(schema="daedalus.rivet_gauge_choice.v1", geometry_mm=[40,80],wall_grid_mm=WALLS,
                mass_cap_kg=MASS_CAP, stress_cap_pa=STRESS_CAP, mass_only_ceiling_mm=max_wall_mm,
                thick_wall_precedent_sha256=PRECEDENT_SHA, density_kg_m3=density, length_m=length, policy_sha256=dev["policy_sha256"],
                development_tasks=development["development_tasks"], development_source_sha256=DEV_SHA,
                grid=grid, development_choice=chosen, choice_sha256=sealed, commissioned_rivet=evaluation,
                split="Latch and clip select; previously observed rivet task evaluates the sealed choice.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
