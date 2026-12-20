"""Size continuous nominal support ratings for four matched station 01 designs."""
import argparse
from fractions import Fraction
from itertools import product
import json
import math

from .embodiment_fixture_section_wall_margin import MATRIX_SHA, THICK_SHA, choose, ref, rounded
from .embodiment_fixture_section_wall_selector import SOURCE

MARGIN_SHA = "196d2bafa96071351431d17b0af59b5ca3d73c1d15daa7c7792158287155635b"


def evidence():
    fixed = ref.frozen("embodiment-fixture-section-wall-margin-v1.json", MARGIN_SHA)
    thin = ref.frozen("embodiment-fixture-section-adoption-matrix-v1.json", MATRIX_SHA)
    thick = ref.frozen("embodiment-fixture-section-design-thick-matrix-v1.json", THICK_SHA)
    origins = ref.frozen("embodiment-fixture-section-origin-matrix-v1.json", SOURCE)
    designs = fixed["designs"]
    for d in designs:
        wall, n = d["actual_wall_mm"], d["updates"]
        bounds = {}
        if wall == 5.9:
            for r in thin["cases"]:
                bounds[r["indicated_mm"], r["velocity_phase"]] = (*r["intervals"]["three" if n == 3 else "four"], "full_interval")
        elif n == 4:
            for r in origins["cases"]:
                if r["actual_mm"] == wall:
                    for phase, key in [(0., "zero"), (.5, "half")]:
                        bounds[r["indicated_mm"], phase] = (*r[key]["stiffness_interval_nm_rad"], "full_interval")
        else:
            for r in thick["cases"]:
                data = r["three_updates"]
                if not data["rating"] or not data["rating"]["passes"]:
                    raise ValueError("Missing verified upper witness for three-update thick wall")
                bounds[r["indicated_mm"], r["velocity_phase"]] = (
                    data["required_stiffness_nm_rad"], d["nominal_stiffness_nm_rad"], "passing_nominal_witness")
        cases = []
        for row in d["station01_margins"]:
            key = row["indicated_mm"], row["velocity_phase"]
            lo, hi, kind = bounds.pop(key)
            if lo != row["required_stiffness_nm_rad"] or not math.isfinite(lo) or lo <= 0 or (
                    hi is not None and (not math.isfinite(hi) or hi < lo)):
                raise ValueError("Inconsistent case interval")
            cases.append(dict(indicated_mm=key[0], velocity_phase=key[1], lower_nm_rad=lo,
                              verified_upper_nm_rad=hi, upper_source=kind))
        if bounds or len(cases) != 6:
            raise ValueError("Expected exactly six matched stiffness intervals")
        d["intervals"] = cases
    return designs


def size(cases, floor):
    if not math.isfinite(floor) or floor < 0:
        raise ValueError("Expected finite nonnegative residual stiffness margin")
    lower = max(c["lower_nm_rad"] for c in cases)
    nominal = rounded((Fraction(lower) + Fraction(floor)) * 10 / 9, True)
    effective = Fraction(nominal) * 9 / 10
    checks = []
    for c in cases:
        upper = c["verified_upper_nm_rad"]
        margin = effective - Fraction(c["lower_nm_rad"])
        status = "verified"
        if upper is not None and nominal > upper:
            status = "unassessed_above_upper_witness" if c["upper_source"] == "passing_nominal_witness" else "infeasible_upper_bound"
        checks.append(dict(**c, effective_margin_nm_rad=rounded(margin, False),
                           lower_pass=margin >= floor, upper_status=status))
    return nominal, checks


def study(mass_caps=(.79,.81), stiffness_caps=(2_010_000,2_030_000), floors=(0.,1.,36500.,37000.)):
    designs = evidence()
    decisions = []
    for floor in floors:
        resized = []
        for d in designs:
            nominal, checks = size(d["intervals"], floor)
            resized.append(dict(d, nominal_stiffness_nm_rad=nominal,
                                minimum_effective_margin_nm_rad=min(c["effective_margin_nm_rad"] for c in checks),
                                resize_checks=checks))
        for mass, cap in product(mass_caps, stiffness_caps):
            fixed = choose(designs, mass, cap, minimum_margin_nm_rad=floor)
            certified = []
            rows = []
            for d in resized:
                single = choose([d], mass, cap, minimum_margin_nm_rad=floor)["checks"][0]
                reasons = single["reasons"]
                reasons.extend(sorted({c["upper_status"] for c in d["resize_checks"] if c["upper_status"] != "verified"}))
                if not reasons:
                    certified.append(d)
                rows.append(dict(single, eligible=not reasons, required_nominal_nm_rad=d["nominal_stiffness_nm_rad"],
                                 checks=d["resize_checks"]))
            selection = choose(certified, mass, cap, minimum_margin_nm_rad=floor)
            best = min((d["worst_transfer_rms_m"] for d in certified), default=math.inf)
            unresolved = [dict(actual_wall_mm=r["actual_wall_mm"], updates=r["updates"]) for r in rows
                          if r["reasons"] == ["unassessed_above_upper_witness"] and r["worst_transfer_rms_m"] <= best]
            decisions.append(dict(unresolved_competitors=unresolved, mass_cap_kg=mass, nominal_cap_nm_rad=cap, required_margin_nm_rad=floor,
                                  fixed_selected=fixed["selected"], resized_selected=selection["selected"],
                                  ranked_verified=selection["ranked_eligible"], candidates=rows))
    return dict(schema="daedalus.fixture_section_wall_resize.v1", split="development",
                source_sha256=[MARGIN_SHA,MATRIX_SHA,THICK_SHA,SOURCE], decisions=decisions,
                station02_at_frozen_ratings=[dict(actual_wall_mm=d["actual_wall_mm"],updates=d["updates"],
                                                   **d["station02"]) for d in designs],
                scope="Continuous support rating sized at 10% loss with nominal upper endpoint checked. "
                      "Thick three-update upper endpoint is conservatively limited to the archived passing rating. "
                      "Tracking RMS and forearm mass use frozen rigid trajectories. Resized station 02 performance is unassessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mass-cap-kg", type=float, nargs="+", default=(.79,.81))
    parser.add_argument("--cap-nm-rad", type=float, nargs="+", default=(2_010_000,2_030_000))
    parser.add_argument("--min-effective-margin-nm-rad", type=float, nargs="+", default=(0.,1.,36500.,37000.))
    args = parser.parse_args()
    try:
        print(json.dumps(study(args.mass_cap_kg,args.cap_nm_rad,args.min_effective_margin_nm_rad),
                         indent=2,sort_keys=True,allow_nan=False))
    except ValueError as error:
        parser.error(str(error))
