"""Recover thin-wall four-update station 02 intervals at the low indicated wall reading."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from functools import partial
import json

from . import embodiment_fixture_section_wall_recovery as recovery
from .embodiment_fixture_section_station_transfer import assess, SOURCE as GEOMETRY_SHA

THREE_SHA="a2e2d58a787e75d67bddb2c9933ee7720b378be57b68f99f25c583dfbc086071"


def evaluate(phase,out,peaks,prior,original,nominal,reading):
    if out["updates_to_adopt"]!=4 or out["task_sha256"]!=recovery.TASK_SHA:
        raise ValueError("Incorrect replay configuration")
    reproduced=assess(dict(outcome=out,plant_section_mm=(80,100,5.90),peaks=peaks[0]),prior)
    if json.loads(json.dumps(reproduced))!=original:
        raise ValueError("Archived four-update rigid, support or peak witness differs")
    structure=out["structure"]
    interval=margin=passes=None
    if reproduced["completed"] and structure is not None:
        passes=False
        if structure["finite_solution"]:
            lo,hi=structure["minimum_nm_rad"],structure["maximum_nm_rad"]
            interval=[lo,hi]
            effective=Fraction(nominal)*9/10
            margin=recovery.rounded(effective-Fraction(lo),False)
            passes=effective>=Fraction(lo)+Fraction(recovery.FLOOR) and (hi is None or nominal<=hi)
    return dict(indicated_mm=reading,velocity_phase=phase,interval_nm_rad=interval,
                passes_resized_support=passes,effective_margin_nm_rad=margin,resized_peaks=peaks[1],
                archived_metrics_and_peaks_verified=True,full_trace_hash_verified=False,
                **{k:original[k] for k in ("prefix_sha256","sample_count","status","transfer_rms_m","terminal","clip_counts","dwell")})


def study(*,reading=5.88):
    trade=recovery.ref.frozen("embodiment-fixture-section-wall-tradeoff-v1.json",recovery.TRADE_SHA)
    three=recovery.ref.frozen("embodiment-fixture-section-wall-recovery-high-v1.json",THREE_SHA)
    archive=recovery.ref.frozen("embodiment-fixture-section-adoption-high-v1.json",recovery.HIGH_SHA)
    geometry=recovery.ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",GEOMETRY_SHA)
    design,=(d for d in trade["designs"] if (d["actual_wall_mm"],d["updates"])==(5.90,4))
    nominal=design["nominal_stiffness_nm_rad"]
    target={(r["indicated_mm"],r["velocity_phase"]) for r in design["cases"] if r["station"]==2 and r["status"]=="unassessed_upper"}
    prior,=(c for c in geometry["cases"] if (c["actual_mm"],c["indicated_mm"])==(5.90,reading))
    orig={r["velocity_phase"]:r["four_updates"] for r in archive["cases"] if r["indicated_mm"]==reading}
    if not {(reading,0.),(reading,.5)}<=target or len(target)!=6 or three["remaining_unassessed_cases"]:
        raise ValueError("Unexpected four-update inventory or three-update control")
    effective=float(Fraction(nominal)*9/10)
    old=archive["four_effective_stiffness_nm_rad"]
    fn=partial(recovery.replay,original_effective=old,new_effective=effective,reading=reading,updates=4)
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=[evaluate(p,out,peaks,prior["half" if p else "zero"],orig[p],nominal,reading)
              for p,(out,peaks) in zip((0.,.5),pool.map(fn,(0.,.5)),strict=True)]
    assessed={(r["indicated_mm"],r["velocity_phase"]) for r in rows if r["passes_resized_support"] is not None}
    return dict(schema="daedalus.fixture_section_wall_four.v1",split="development",task_id=recovery.TASK,
                task_sha256=recovery.TASK_SHA,source_sha256=[recovery.TRADE_SHA,THREE_SHA,recovery.HIGH_SHA,GEOMETRY_SHA],
                actual_mm=5.90,indicated_mm=reading,updates=4,nominal_nm_rad=nominal,original_effective_nm_rad=old,
                resized_effective_nm_rad=effective,loss_fraction=.1,required_effective_margin_nm_rad=recovery.FLOOR,
                budget_m=1e-6,cases=rows,remaining_unassessed_cases=sorted(target-assessed),
                scope="Original archived summary, prefix and bending/displacement peak witnesses verified. The source "
                      "lacks a complete trajectory digest. Only the four-update intervals for this reading are recovered.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
