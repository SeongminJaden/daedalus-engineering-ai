"""Rank two frozen supports and update schedules on six matched station 02 conditions."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from itertools import product
import json
import math

from .embodiment_fixture_section_wall_interaction import PHASE_SHA, LOW_SHA, ZERO_SHA, paired, transfer

SOURCES = [
    ("transfer",ZERO_SHA,6.10,0.),("phase",PHASE_SHA,6.10,.5),("reading",LOW_SHA,6.08,0.),
    ("interaction","3a552f20503db41cdb646eda0b193fb1127164232bff155932db1e3bf697d076",6.08,.5),
    ("symmetry","ba9876e1d5ccb7dae0a8f403d6a2cea8845b3c245c8f5c8bf14ea8d909e4d297",6.12,0.)]


def replay(design):
    updates,nominal=design
    case=transfer.measure(6.10,controller_wall_mm=6.12,velocity_phase=.5,
                          support=float(Fraction(nominal)*9/10),task_id=transfer.TASK,adoption_updates=updates)
    return transfer.summarize(case,updates,nominal)


def rank(cells,designs):
    if set(cells)!=set(product((6.08,6.10,6.12),(0.,.5))):
        raise ValueError("Expected six distinct matched conditions")
    summaries=[]
    for updates,nominal in designs:
        rows=[]
        for (reading,phase),cases in sorted(cells.items()):
            if sorted((r["updates"],r["nominal_nm_rad"]) for r in cases)!=sorted(designs):
                raise ValueError("Missing, duplicate or different design")
            r,=(r for r in cases if r["updates"]==updates)
            rms=r["rigid_metrics"]["transfer_rms_m"]
            rows.append(dict(indicated_mm=reading,velocity_phase=phase,passes=r["joint_pass"],transfer_rms_m=rms,
                             effective_margin_nm_rad=r["effective_margin_nm_rad"],stiffness_interval_nm_rad=r["stiffness_interval_nm_rad"],
                             status=r["run"]["status"],dwell=r["rigid_metrics"]["dwell_pass"],clip_count=r["rigid_metrics"]["clip_count"]))
        eligible=all(r["passes"] and r["transfer_rms_m"] is not None and math.isfinite(r["transfer_rms_m"]) for r in rows)
        worst=max(r["transfer_rms_m"] for r in rows) if eligible else None
        margins=[r["effective_margin_nm_rad"] for r in rows]
        margin=min(margins) if all(x is not None for x in margins) else None
        summaries.append(dict(updates=updates,nominal_nm_rad=nominal,eligible=eligible,cases=rows,
                              worst_transfer_rms_m=worst,worst_cases=[r for r in rows if worst is not None and r["transfer_rms_m"]==worst],
                              minimum_effective_margin_nm_rad=margin,
                              limiting_cases=[r for r in rows if margin is not None and r["effective_margin_nm_rad"]==margin]))
    qualified=sorted((d for d in summaries if d["eligible"]),key=lambda d:d["worst_transfer_rms_m"])
    return dict(designs=summaries,ranked_eligible=[d["updates"] for d in qualified],
                selected=[d["updates"] for d in qualified if d["worst_transfer_rms_m"]==qualified[0]["worst_transfer_rms_m"]])


def study():
    designs=transfer.frozen_ratings()
    cells={}
    for name,sha,reading,phase in SOURCES:
        d=transfer.ref.frozen(f"embodiment-fixture-section-wall-{name}-v1.json",sha)
        if (d["task_sha256"],d["station01_resize_sha256"],d["actual_mm"],d["indicated_mm"],d["velocity_phase"])!=(
                transfer.TASK_SHA,transfer.SOURCE,6.10,reading,phase):
            raise ValueError("Mismatched station, geometry, reading or encoder origin")
        cells[reading,phase]=d["cases"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(replay,designs))
    cells[6.12,.5]=rows
    a,b=rows
    prefix=a["prefit_prefix_count"]==b["prefit_prefix_count"]==98
    if prefix and (a["prefit_prefix_sha256"]!=b["prefit_prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("High half-phase schedules disagree before adoption")
    return dict(schema="daedalus.fixture_section_wall_matrix.v1",split="development",task_id=transfer.TASK,
                task_sha256=transfer.TASK_SHA,station01_resize_sha256=transfer.SOURCE,
                source_sha256={name:sha for name,sha,_,_ in SOURCES},actual_mm=6.10,indicated_mm=6.12,
                velocity_phase=.5,budget_m=1e-6,loss_fraction=.1,required_margin_nm_rad=transfer.FLOOR,
                common_prefit_history_and_fit_verified=prefix,cases=rows,
                high_phase_comparisons=[paired(z,h) for z,h in zip(cells[6.12,0.],rows,strict=True)],
                **rank(cells,designs),scope="Rank schedules passing all six discrete station 02 cases by lowest worst "
                "rigid transfer position RMS. Both frozen supports undergo their own 10% shortfall and reserve "
                "screen. Sampled one-way structural estimates, one development station.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
