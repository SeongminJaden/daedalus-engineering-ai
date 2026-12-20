"""Compare four station 01 sized designs across both development stations at a common reserve."""
import argparse
from fractions import Fraction
from itertools import product
import json
import math

from .embodiment_fixture_section_design_selector import HIGH_SHA, rigid
from .embodiment_fixture_section_wall_margin import WALL_SHA
from .embodiment_fixture_section_wall_transfer import FLOOR, SOURCE, ref

MATRIX_SHA="ce6be049a45b05197ef0007a097673b9173d1f1d559f28f3f307ebbf0b46148d"
CAPS=(2010000.,2030000.,2050000.,2070000.)
MASSES=(.79,.81)


def case_status(rigid_pass, nominal, lower, upper, archived_upper_only):
    if not rigid_pass:
        return "failed_rigid"
    if lower is None:
        return "unassessed_lower"
    if Fraction(nominal)*9/10 < Fraction(lower)+Fraction(FLOOR):
        return "failed_reserve"
    if upper is not None and nominal > upper:
        return "unassessed_upper" if archived_upper_only else "failed_upper"
    return "verified"


def evidence():
    resized=ref.frozen("embodiment-fixture-section-wall-resize-v1.json",SOURCE)
    cell,=(r for r in resized["decisions"] if (r["required_margin_nm_rad"],r["mass_cap_kg"],r["nominal_cap_nm_rad"])==(FLOOR,.81,2030000))
    walls=ref.frozen("embodiment-fixture-section-wall-selector-v1.json",WALL_SHA)
    thick=ref.frozen("embodiment-fixture-section-wall-matrix-v1.json",MATRIX_SHA)
    thin=ref.frozen("embodiment-fixture-section-adoption-high-v1.json",HIGH_SHA)
    if thick["station01_resize_sha256"]!=SOURCE or thick["required_margin_nm_rad"]!=FLOOR:
        raise ValueError("Mismatched station 01 rating basis")
    designs=[]
    for c in cell["candidates"]:
        wall,n,nominal=c["actual_wall_mm"],c["updates"],c["required_nominal_nm_rad"]
        d,=(w for w in walls["designs"] if (w["actual_wall_mm"],w["updates"])==(wall,n))
        rows=[]
        def add(station, reading, phase, metrics, lo, hi, witness):
            passed=metrics["completed"] and metrics["dwell_pass"] and metrics["clip_count"]==0
            rms=metrics["transfer_rms_m"]
            rows.append(dict(station=station,indicated_mm=reading,velocity_phase=phase,transfer_rms_m=rms,
                             lower_nm_rad=lo,upper_or_verified_witness_nm_rad=hi,upper_is_witness=witness,
                             status=case_status(passed and rms is not None and math.isfinite(rms),nominal,lo,hi,witness)))
        for r in d["station01"]:
            v,=(v for v in c["checks"] if (v["indicated_mm"],v["velocity_phase"])==(r["indicated_mm"],r["velocity_phase"]))
            add(1,r["indicated_mm"],r["velocity_phase"],r,v["lower_nm_rad"],v["verified_upper_nm_rad"],v["upper_source"]=="passing_nominal_witness")
        if wall==6.10:
            design,=(v for v in thick["designs"] if v["updates"]==n and v["nominal_nm_rad"]==nominal)
            for r in design["cases"]:
                lo,hi=r["stiffness_interval_nm_rad"]
                add(2,r["indicated_mm"],r["velocity_phase"],dict(completed=r["status"]=="completed",dwell_pass=r["dwell"],**{
                    k:r[k] for k in ("clip_count","transfer_rms_m")}),lo,hi,False)
        else:
            for v in thin["cases"]:
                r=v["three_updates" if n==3 else "four_updates"]
                rating=r["rating" if n==3 else "full_support_check"]
                if not rating or not rating["passes"] or rating["effective_minimum_nm_rad"]!=d["nominal_stiffness_nm_rad"]*9/10:
                    raise ValueError("Missing archived nominal witness")
                add(2,v["indicated_mm"],v["velocity_phase"],rigid(r["run"] if n==3 else r),
                    r["required_stiffness_nm_rad"],d["nominal_stiffness_nm_rad"],True)
        cells={(r["station"],round(r["indicated_mm"]-wall,2),r["velocity_phase"]) for r in rows}
        if len(rows)!=12 or cells!=set(product((1,2),(-.02,0.,.02),(0.,.5))):
            raise ValueError("Incomplete matched factorial")
        designs.append(dict(actual_wall_mm=wall,updates=n,forearm_mass_kg=d["forearm_mass_kg"],
                            nominal_stiffness_nm_rad=nominal,cases=rows))
    return designs


def select(designs,mass,cap,stations):
    if not all(math.isfinite(x) and x>0 for x in (mass,cap)):
        raise ValueError("Expected finite positive caps")
    checks=[]
    for d in designs:
        rows=[r for r in d["cases"] if r["station"] in stations]
        failures=[r for r in rows if r["status"].startswith("failed")]
        unknown=[r for r in rows if r["status"].startswith("unassessed")]
        over=[]
        if d["nominal_stiffness_nm_rad"]>cap: over.append("nominal_stiffness")
        if d["forearm_mass_kg"]>mass: over.append("forearm_mass")
        worst=max(r["transfer_rms_m"] for r in rows) if all(r["transfer_rms_m"] is not None for r in rows) else None
        checks.append(dict(design=[d["actual_wall_mm"],d["updates"]],cap_failures=over,failed_cases=len(failures),
                           unassessed_cases=len(unknown),worst_rms_m=worst,
                           worst_cases=[r for r in rows if worst is not None and r["transfer_rms_m"]==worst],
                           status="failed" if over or failures else "unassessed" if unknown else "verified"))
    verified=[c for c in checks if c["status"]=="verified"]
    best=min((c["worst_rms_m"] for c in verified),default=math.inf)
    return dict(checks=checks,selected_verified=[c["design"] for c in verified if c["worst_rms_m"]==best],
                unresolved_competitors=[c["design"] for c in checks if c["status"]=="unassessed" and
                                        (c["worst_rms_m"] is None or c["worst_rms_m"]<=best)])


def study(masses=MASSES,caps=CAPS):
    designs=evidence()
    return dict(schema="daedalus.fixture_section_wall_tradeoff.v1",split="development",required_effective_margin_nm_rad=FLOOR,
                source_sha256=[SOURCE,WALL_SHA,MATRIX_SHA,HIGH_SHA],designs=designs,
                decisions=[dict(mass_cap_kg=m,nominal_cap_nm_rad=k,station01=select(designs,m,k,[1]),
                                both_stations=select(designs,m,k,[1,2])) for m,k in product(masses,caps)],
                scope="Frozen station 01 minimum nominal supports at 36,500 N m/rad residual after 10% loss. "
                      "Mass cap applies only to the forearm. Rank qualified designs by worst rigid tracking RMS. "
                      "Thin-wall station 02 passes at a lower archived nominal rating establish only lower witnesses "
                      "for the unknown upper stiffness endpoints. No new simulation or held-out performance.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mass-cap-kg",nargs="+",type=float,default=MASSES)
    p.add_argument("--cap-nm-rad",nargs="+",type=float,default=CAPS)
    a=p.parse_args()
    try: print(json.dumps(study(a.mass_cap_kg,a.cap_nm_rad),indent=2,sort_keys=True,allow_nan=False))
    except ValueError as e: p.error(str(e))
