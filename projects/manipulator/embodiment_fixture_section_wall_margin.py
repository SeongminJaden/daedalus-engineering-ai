"""Select frozen wall and schedule designs with an optional effective stiffness reserve."""
import argparse
from fractions import Fraction
from itertools import product
import json

from .embodiment_fixture_section_wall_selector import THICK_SHA, choose, ref
from .embodiment_fixture_section_design_selector import MATRIX_SHA
from .embodiment_fixture_section_support_tolerance import rounded

WALL_SHA="9e705c002ea167219ae539fa43d11b8e0ab4af032509fa197a98605853044c67"


def evidence():
    original=ref.frozen("embodiment-fixture-section-wall-selector-v1.json",WALL_SHA)
    thin=ref.frozen("embodiment-fixture-section-adoption-matrix-v1.json",MATRIX_SHA)
    thick=ref.frozen("embodiment-fixture-section-design-thick-matrix-v1.json",THICK_SHA)
    designs=[]
    for d in original["designs"]:
        wall,updates=d["actual_wall_mm"],d["updates"]
        name="three" if updates==3 else "four"
        retained=Fraction(d["nominal_stiffness_nm_rad"])*9/10
        rows=[]
        for c in (thin if wall==5.90 else thick)["cases"]:
            if wall==5.90:
                interval=c["intervals"][name]
                required=interval[0] if interval else None
            else:
                required=c[name+"_updates"]["required_stiffness_nm_rad"]
            margin=rounded(retained-Fraction(required),False) if required is not None else None
            rows.append(dict(indicated_mm=c["indicated_mm"],velocity_phase=c["velocity_phase"],
                             required_stiffness_nm_rad=required,effective_margin_nm_rad=margin))
        if len(rows)!=6 or {(r["indicated_mm"],r["velocity_phase"]) for r in rows}!={
                (r["indicated_mm"],r["velocity_phase"]) for r in d["station01"]}:
            raise ValueError("Margin evidence does not cover the matched station 01 cases")
        worst=min(r["effective_margin_nm_rad"] for r in rows) if all(r["effective_margin_nm_rad"] is not None for r in rows) else None
        designs.append(dict(d,minimum_effective_margin_nm_rad=worst,station01_margins=rows,
                            limiting_margin_cases=[r for r in rows if worst is not None and r["effective_margin_nm_rad"]==worst]))
    return designs


def study(mass_caps=(.79,.81),stiffness_caps=(2_010_000,2_030_000),floors=(0.,)):
    designs=evidence()
    decisions=[]
    for mass,stiffness,floor in product(mass_caps,stiffness_caps,floors):
        verdict=choose(designs,mass,stiffness,minimum_margin_nm_rad=floor)
        decisions.append(dict(verdict,required_effective_margin_nm_rad=floor))
    return dict(schema="daedalus.fixture_section_wall_margin.v1",source_sha256=[WALL_SHA,MATRIX_SHA,THICK_SHA],
                split="development",designs=designs,decisions=decisions,
                scope="Inclusive minimum effective stiffness margin across all six station 01 cases after 10% loss. "
                      "The nominal rating is fixed for each schedule. Compare only matched station 01 RMS. "
                      "Station 02 thick-wall evidence remains unassessed. Margins round toward negative infinity.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mass-cap-kg",type=float,nargs="+",default=(.79,.81))
    parser.add_argument("--cap-nm-rad",type=float,nargs="+",default=(2_010_000,2_030_000))
    parser.add_argument("--min-effective-margin-nm-rad",type=float,nargs="+",default=(0.,))
    args=parser.parse_args()
    try:
        print(json.dumps(study(args.mass_cap_kg,args.cap_nm_rad,args.min_effective_margin_nm_rad),indent=2,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
