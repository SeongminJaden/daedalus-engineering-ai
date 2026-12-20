"""Recover two station 02 stiffness intervals for the resized thin-wall three-update design."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from functools import partial
import json

from .embodiment_fixture_section_ramp_stress import matched_point, run_case
from .embodiment_fixture_section_wall_tradeoff import HIGH_SHA, FLOOR, ref
from .embodiment_fixture_section_wall_transfer import TASK, TASK_SHA, rounded

TRADE_SHA="69f429c1d39f066d49440bb27a223171d49a807da316d2de4a8d492ae89e4fe3"
READING=5.88


def replay(phase,*,original_effective,new_effective,reading=READING,updates=3):
    peaks=[{},{}]
    def capture(state,link,moment,static,coef):
        if link.genome.section.wall_thickness_m!=5.90/1000:
            raise ValueError("Wrong beam wall")
        for table,support in zip(peaks,(original_effective,new_effective)):
            sample=matched_point(state,link,moment,static,coef,support=support)
            for key in ("bending_pa","displacement_m"):
                if key not in table or abs(sample[key])>abs(table[key][key]):
                    table[key]=sample
    out=run_case(updates,dims=(80,100,5.90),controller_dims=(80,100,reading),velocity_phase=phase,task_id=TASK,observe=capture)
    return out,peaks


def verify(out,peaks,original,nominal,phase,*,reading=READING):
    if (out["task_sha256"]!=TASK_SHA or out["updates_to_adopt"]!=3 or out["run"]!=original["run"] or
        out["sample_count"]!=original["sample_count"] or out["prefix_sha256"]!=original["prefix_sha256"] or
        json.loads(json.dumps(peaks[0]))!=original["peaks"]):
        raise ValueError("Archived rigid trajectory metrics, prefix, or original structural witnesses differ")
    struct=out["structure"]
    complete=out["run"]["status"]=="completed" and out["sample_count"]==768
    interval=margin=passes=None
    if complete and struct is not None:
        passes=False
        if struct["finite_solution"]:
            lo,hi=struct["minimum_nm_rad"],struct["maximum_nm_rad"]
            if lo!=original["required_stiffness_nm_rad"]:
                raise ValueError("Inconsistent reproduced interval lower endpoint")
            retained=Fraction(nominal)*9/10
            interval=[lo,hi]
            margin=rounded(retained-Fraction(lo),False)
            passes=retained>=Fraction(lo)+Fraction(FLOOR) and (hi is None or nominal<=hi)
    return dict(velocity_phase=phase,indicated_mm=reading,status=out["run"]["status"],sample_count=out["sample_count"],
                prefix_sha256=out["prefix_sha256"],archived_run_and_original_peaks_verified=True,full_trace_hash_verified=False,
                interval_nm_rad=interval,effective_margin_nm_rad=margin,passes_resized_support=passes,
                transfer_rms_m=out["run"]["transfer_position_rms_m"],dwell=out["run"]["criterion"],
                clip_counts=out["run"]["clip_counts"],resized_peaks=peaks[1])


def study(*,reading=READING):
    trade=ref.frozen("embodiment-fixture-section-wall-tradeoff-v1.json",TRADE_SHA)
    archive=ref.frozen("embodiment-fixture-section-adoption-high-v1.json",HIGH_SHA)
    design,=(d for d in trade["designs"] if (d["actual_wall_mm"],d["updates"])==(5.90,3))
    nominal=design["nominal_stiffness_nm_rad"]
    retained=float(Fraction(nominal)*9/10)
    missing=[r for r in design["cases"] if r["station"]==2 and r["status"]=="unassessed_upper"]
    cells={(r["indicated_mm"],r["velocity_phase"]) for r in missing}
    targets={(reading,p) for p in (0.,.5)}
    if len(cells)!=6 or not targets<=cells or archive["task_id"]!=TASK or trade["required_effective_margin_nm_rad"]!=FLOOR:
        raise ValueError("Unexpected frozen sizing or missing-case inventory")
    originals={r["velocity_phase"]:r["three_updates"] for r in archive["cases"] if r["indicated_mm"]==reading}
    prior=archive["three_effective_stiffness_nm_rad"]
    fn=partial(replay,reading=reading,original_effective=prior,new_effective=retained)
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=[verify(out,peaks,originals[p],nominal,p,reading=reading) for p,(out,peaks) in zip((0.,.5),pool.map(fn,(0.,.5)),strict=True)]
    return dict(schema="daedalus.fixture_section_wall_recovery.v1",split="development",task_id=TASK,task_sha256=TASK_SHA,
                source_sha256=[TRADE_SHA,HIGH_SHA],actual_mm=5.90,indicated_mm=reading,updates=3,budget_m=1e-6,
                nominal_nm_rad=nominal,resized_effective_nm_rad=retained,original_effective_nm_rad=prior,
                required_effective_margin_nm_rad=FLOOR,loss_fraction=.1,cases=rows,
                remaining_unassessed_cases=sorted(cells-targets),scope="Replay matched archived rigid outputs, 98-sample prefix "
                "and original structural peak witnesses. The earlier archive lacks a complete state trace digest. "
                "A null upper endpoint inside a recovered interval is unbounded. One-way sampled structural model.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
