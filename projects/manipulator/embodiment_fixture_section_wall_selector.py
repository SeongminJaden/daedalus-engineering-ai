"""Select a wall and controller schedule over six matched station 01 conditions."""
import argparse
from itertools import product
import json
import math

from .embodiment_fixture_section_design_selector import SOURCE, ref, rigid
from .embodiment_fixture_section_design_thick import SELECTOR_SHA

THICK_SHA="9f7fb5946424fb40994e9bca0993df7a3249ed81234ccedb0ca403a132bc3568"
CELLS=set(product((-.02,0.,.02),(0.,.5)))


def qualifies(r):
    return (r["completed"] and r["support_pass"] and r["dwell_pass"] and r["clip_count"]==0
            and r["transfer_rms_m"] is not None and math.isfinite(r["transfer_rms_m"]))


def evidence():
    thin=ref.frozen("embodiment-fixture-section-design-selector-v1.json",SELECTOR_SHA)
    thick=ref.frozen("embodiment-fixture-section-design-thick-matrix-v1.json",THICK_SHA)
    geometry=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    designs=[]
    for wall,updates in product((5.90,6.10),(3,4)):
        masses={r[key]["mass_kg"] for r in geometry["cases"] if r["actual_mm"]==wall for key in ("zero","half")}
        if len(masses)!=1:
            raise ValueError("Inconsistent physical forearm mass")
        base,=(d for d in thin["designs"] if d["updates"]==updates)
        nominal=base["nominal_stiffness_nm_rad"]
        if nominal!=thick["nominal_stiffness_nm_rad"][str(updates)]:
            raise ValueError("Wall candidates use different frozen schedule ratings")
        if wall==5.90:
            rows=[r for r in base["cases"] if r["task_id"]=="panel_rows-01"]
            external=[r for r in base["cases"] if r["task_id"]=="panel_rows-02"]
        else:
            external=[]
            rows=[]
            for c in thick["cases"]:
                run=c["three_updates"]["run"] if updates==3 else c["four_updates"]
                rating=c["three_updates"]["rating"] if updates==3 else c["four_update_rating"]
                rows.append(dict(task_id=thick["task_id"],indicated_mm=c["indicated_mm"],velocity_phase=c["velocity_phase"],
                                 support_pass=rating["passes"] if rating else None,**rigid(run)))
        if len(rows)!=6 or {(round(r["indicated_mm"]-wall,8),r["velocity_phase"]) for r in rows}!=CELLS:
            raise ValueError("Candidates must use identical signed readings and encoder origins")
        scored=[r for r in rows if r["completed"] and r["transfer_rms_m"] is not None]
        worst=max((r["transfer_rms_m"] for r in scored),default=None)
        designs.append(dict(actual_wall_mm=wall,updates=updates,forearm_mass_kg=masses.pop(),
                           nominal_stiffness_nm_rad=nominal,station01=rows,failed_cases=[r for r in rows if not qualifies(r)],
                           worst_transfer_rms_m=worst,worst_witnesses=[r for r in scored if r["transfer_rms_m"]==worst],
                           station02=dict(status="available" if external else "unassessed",cases=external)))
    return designs


def choose(designs,mass_cap,stiffness_cap,*,minimum_margin_nm_rad=None):
    if minimum_margin_nm_rad is not None and (not math.isfinite(minimum_margin_nm_rad) or minimum_margin_nm_rad<0):
        raise ValueError("Minimum effective stiffness margin must be finite and nonnegative")
    if not all(math.isfinite(v) and v>0 for v in (mass_cap,stiffness_cap)):
        raise ValueError("Mass and stiffness caps must be finite and positive")
    rows=[]
    for d in designs:
        mass=mass_cap-d["forearm_mass_kg"]
        stiffness=stiffness_cap-d["nominal_stiffness_nm_rad"]
        reasons=[]
        if mass<0:
            reasons.append("forearm_mass_exceeds_cap")
        if stiffness<0:
            reasons.append("nominal_stiffness_exceeds_cap")
        if len(d["station01"])!=6 or d["failed_cases"] or d["worst_transfer_rms_m"] is None:
            reasons.append("failed_or_incomplete_station01")
        margin_fields={}
        if minimum_margin_nm_rad is not None:
            available=d.get("minimum_effective_margin_nm_rad")
            if available is not None and not math.isfinite(available):
                available=None
            if available is None or available<minimum_margin_nm_rad:
                reasons.append("effective_stiffness_margin_unassessed" if available is None else "insufficient_effective_stiffness_margin")
            margin_fields["effective_margin_surplus_nm_rad"]=available-minimum_margin_nm_rad if available is not None else None
        rows.append(dict(**margin_fields,actual_wall_mm=d["actual_wall_mm"],updates=d["updates"],mass_headroom_kg=mass,
                         stiffness_headroom_nm_rad=stiffness,reasons=reasons,eligible=not reasons,
                         worst_transfer_rms_m=d["worst_transfer_rms_m"]))
    eligible=sorted((r for r in rows if r["eligible"]),key=lambda r:r["worst_transfer_rms_m"])
    return dict(mass_cap_kg=mass_cap,nominal_cap_nm_rad=stiffness_cap,
                status="selected" if eligible else "no_feasible_design",checks=rows,
                ranked_eligible=[dict(actual_wall_mm=r["actual_wall_mm"],updates=r["updates"],
                                      worst_transfer_rms_m=r["worst_transfer_rms_m"]) for r in eligible],
                selected=[dict(actual_wall_mm=r["actual_wall_mm"],updates=r["updates"]) for r in eligible
                          if r["worst_transfer_rms_m"]==eligible[0]["worst_transfer_rms_m"]])


def study(mass_caps=(.77,.79,.81),stiffness_caps=(2_000_000,2_010_000,2_030_000)):
    designs=evidence()
    return dict(schema="daedalus.fixture_section_wall_selector.v1",source_sha256=[SELECTOR_SHA,THICK_SHA,SOURCE],
                split="development",designs=designs,decisions=[choose(designs,m,k) for m,k in product(mass_caps,stiffness_caps)],
                scope="Rank by worst transfer RMS across the same six station 01 signed errors and encoder origins. "
                      "Mass cap covers only the forearm link. Stiffness cap covers nominal rating, with qualification "
                      "at up to 10% loss. Separate station 02 evidence exists only for the thinner wall.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mass-cap-kg",type=float,nargs="+",default=(.77,.79,.81))
    parser.add_argument("--cap-nm-rad",type=float,nargs="+",default=(2_000_000,2_010_000,2_030_000))
    args=parser.parse_args()
    try:
        print(json.dumps(study(args.mass_cap_kg,args.cap_nm_rad),indent=2,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
