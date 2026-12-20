"""Reading effects at matched encoder origins on both development stations."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_station_transfer import EFFECTIVE, NOMINAL, SOURCE, TASK, assess, ref, transfer

TRANSFER_SHA="18062bef36aabb384222b1ecf524aa93ce625445318e18f40c020f7cd64f1ad8"
MISSING=((5.88,0.),(5.92,.5))


def responses(run):
    terminal=run["terminal"]
    peaks=run["peaks"]
    return dict(terminal_m=terminal["position_norm_m"] if terminal else None,
                first_confirmed_s=run["dwell"]["first_confirmed_s"],transfer_rms_m=run["transfer_rms_m"],
                required_stiffness_nm_rad=run["required_stiffness_nm_rad"],
                peak_abs_bending_pa=abs(peaks["bending_pa"]["bending_pa"]) if "bending_pa" in peaks else None,
                peak_displacement_m=peaks["displacement_m"]["displacement_m"] if "displacement_m" in peaks else None)


def difference(low,high):
    a,b=responses(low),responses(high)
    if any(r["status"]!="completed" for r in (low,high)):
        return {key:None for key in a}
    return {key:b[key]-v if v is not None and b[key] is not None else None for key,v in a.items()}


def study():
    src=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    prior=ref.frozen("embodiment-fixture-section-station-transfer-v1.json",TRANSFER_SHA)
    cases={(c["indicated_mm"],c["velocity_phase"]):c for c in prior["cases"]}
    if prior["source_sha256"]!=SOURCE or prior["target_task_id"]!=TASK or set(cases)!={(5.88,.5),(5.92,0.)}:
        raise ValueError("Unexpected frozen station controls")
    with ProcessPoolExecutor(max_workers=2) as pool:
        for cell,result in zip(MISSING,pool.map(transfer,MISSING),strict=True):
            indicated,phase=cell
            old,=(r for r in src["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.90,indicated))
            key="half" if phase else "zero"
            cases[cell]=dict(actual_mm=5.90,indicated_mm=indicated,velocity_phase=phase,
                             station01=old[key]["metrics"],station01_rating=old["ratings"][key],
                             station01_peak_support_nm_rad=src[f"{key}_metrics_displacement_support_nm_rad"],
                             station02=assess(result,old[key]))
    effects=[]
    for station in ("station01","station02"):
        for phase in (0.,.5):
            low,high=(cases[indicated,phase] for indicated in (5.88,5.92))
            effects.append(dict(station=station,velocity_phase=phase,
                                peak_support_nm_rad=low["station01_peak_support_nm_rad"] if station=="station01" else EFFECTIVE,
                                high_minus_low=difference(low[station],high[station])))
    return dict(schema="daedalus.fixture_section_station_cross.v1",source_sha256=[SOURCE,TRANSFER_SHA],
                split="development",actual_wall_mm=5.90,nominal_stiffness_nm_rad=NOMINAL,
                effective_stiffness_nm_rad=EFFECTIVE,new_station02_cells=MISSING,
                cases=[cases[k] for k in sorted(cases)],reading_effects=effects,
                scope="Each difference raises the indicated wall from 5.88 to 5.92 mm at one station and origin. "
                      "Stiffness verdicts share a common rating. Half-origin station 01 displacement peaks "
                      "use 1.8 MN m/rad; the remaining peaks use 1.8056025 MN m/rad. Sampled one-way structural model.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
