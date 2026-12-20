"""Matched-reading station 01 pilot at the low manufactured wall of the mass-sized forearm."""
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
from functools import partial
import json

from . import embodiment_intermediate_wall as pilot
from .embodiment_wall_mass import PILOT_SHA, ref

MASS_SHA="54fb8dd9ddd9b63bca6bd79875139869bf7daa9e4d8c3efa679760c7ce95a5bd"


def study():
    mass=ref.frozen("embodiment-wall-mass-v1.json",MASS_SHA)
    prior=ref.frozen("embodiment-intermediate-wall-v1.json",PILOT_SHA)
    grid=mass["toleranced_grid"]
    selected=grid["selected"]
    wall=float(Decimal(str(selected["nominal_mm"]))-Decimal(str(grid["symmetric_wall_tolerance_mm"])))
    if mass["pilot_sha256"]!=PILOT_SHA or prior["condition_id"]!=pilot.CONDITION or (
            prior["common_nominal_nm_rad"],prior["required_margin_nm_rad"])!=(pilot.NOMINAL,pilot.FLOOR):
        raise ValueError("Unexpected mass selection or pilot control")
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(partial(pilot.simulate,wall_mm=wall),(3,4)))
    a,b=rows
    prefix=a["prefix_count"]==b["prefix_count"]==98
    if prefix and (a["prefix_sha256"]!=b["prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("Lower endpoint schedules differ before adoption")
    deltas=[]
    for r,c in zip(rows,prior["cases"],strict=True):
        if r["updates"]!=c["updates"]:
            raise ValueError("Mismatched pilot schedule")
        complete=r["rigid"]["completed"] and c["rigid"]["completed"]
        deltas.append(dict(updates=r["updates"],transfer_rms_m=r["rigid"]["transfer_rms_m"]-c["rigid"]["transfer_rms_m"] if complete else None,
                           effective_margin_nm_rad=r["support"]["effective_margin_nm_rad"]-c["support"]["effective_margin_nm_rad"]
                           if r["support"] and c["support"] else None))
    return dict(schema="daedalus.wall_lower_endpoint.v1",split="development",mass_selection_sha256=MASS_SHA,
                pilot_sha256=PILOT_SHA,condition_id=pilot.CONDITION,task_sha256=pilot.TASK_SHA,
                nominal_wall_mm=selected["nominal_mm"],manufacturing_wall_tolerance_mm=grid["symmetric_wall_tolerance_mm"],
                physical_section_mm=[80,100,wall],indicated_mm=wall,reading_error_mm=0.,velocity_phase=0.,
                forearm_mass_cap_kg=mass["mass_cap_kg"],worst_manufactured_mass_kg=selected["maximum_mass_kg"],
                common_nominal_nm_rad=pilot.NOMINAL,loss_fraction=.1,required_margin_nm_rad=pilot.FLOOR,
                displacement_limit_m=prior["displacement_limit_m"],peak_evaluation_support_nm_rad=prior["peak_evaluation_support_nm_rad"],
                common_prefix_and_fit_verified=prefix,cases=rows,lower_minus_6mm_pilot=deltas,
                scope="Two schedules at one station 01 condition. The plant, controller, predictor and estimator use "
                      "the same manufactured lower wall. Upper wall mass is separately verified by the frozen mass "
                      "model. Structural and tracking observations cover this single wall and encoder origin.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
