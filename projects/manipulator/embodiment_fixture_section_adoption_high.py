"""Complete all six frozen three-/four-update transfer pairs on station 02."""
from concurrent.futures import ProcessPoolExecutor
import json
from .embodiment_fixture_section_adoption_transfer import MATCHED_SHA, MATRIX_SHA, EFFECTIVE, NOMINAL, compare, ref, simulate
from .embodiment_fixture_section_adoption_zero import HALF_SHA

ZERO_SHA="9bbaccf94a3c0b4a5d5dbf00cae90130874d1eed8a7e91dfa20631819fc60618"


def high(phase):
    return simulate(5.92,phase=phase)


def summarize(rows,three):
    runs=[row["three_updates"]["run"] if three else row["four_updates"] for row in rows]
    checks=[row["three_updates"]["rating"] if three else row["four_updates"]["full_support_check"] for row in rows]
    dwell=[r["criterion"] if three else r["dwell"] for r in runs]
    peaks=[row["three_updates" if three else "four_updates"]["peaks"] for row in rows]
    return dict(assigned=len(rows),completed=sum(r["status"]=="completed" for r in runs),
                support_pass_count=sum(bool(c and c["passes"]) for c in checks),
                dwell_pass_count=sum(d["ever_qualified"] for d in dwell),
                clip_count=sum(sum(r["clip_counts"]) for r in runs),
                worst_transfer_rms_m=max((r["transfer_position_rms_m" if three else "transfer_rms_m"]
                                          for r in runs if r["status"]=="completed"),default=None),
                latest_confirmation_s=max((d["first_confirmed_s"] for d in dwell if d["ever_qualified"]),default=None),
                largest_sampled_displacement_m=max((p["displacement_m"]["displacement_m"] for p in peaks if "displacement_m" in p),default=None))


def study():
    archive=[ref.frozen("embodiment-fixture-section-adoption-zero-v1.json",ZERO_SHA),
             ref.frozen("embodiment-fixture-section-adoption-transfer-v1.json",HALF_SHA)]
    matched=ref.frozen("embodiment-fixture-section-station-matched-v1.json",MATCHED_SHA)
    rows=[]
    for phase,a in zip((0.,.5),archive,strict=True):
        if a["velocity_phase"]!=phase or a["source_sha256"]!=[MATRIX_SHA,MATCHED_SHA] or a["three_nominal_stiffness_nm_rad"]!=NOMINAL:
            raise ValueError("Inconsistent archived controls")
        rows.extend(dict(r,velocity_phase=phase) for r in a["cases"])
    with ProcessPoolExecutor(max_workers=2) as pool:
        for phase,case in zip((0.,.5),pool.map(high,(0.,.5)),strict=True):
            four,=(r["station02"] for r in matched["cases"] if (r["indicated_mm"],r["velocity_phase"])==(5.92,phase))
            rows.append(dict(compare(5.92,case,four),velocity_phase=phase))
    rows.sort(key=lambda r:(r["indicated_mm"],r["velocity_phase"]))
    if [(r["indicated_mm"],r["velocity_phase"]) for r in rows]!=[(w,p) for w in (5.88,5.90,5.92) for p in (0.,.5)]:
        raise ValueError("Incomplete station 02 matrix")
    return dict(schema="daedalus.fixture_section_adoption_high.v1",split="development",task_id="panel_rows-02",
                source_sha256=[ZERO_SHA,HALF_SHA,MATCHED_SHA,MATRIX_SHA],actual_mm=5.90,
                three_effective_stiffness_nm_rad=EFFECTIVE,four_effective_stiffness_nm_rad=matched["effective_stiffness_nm_rad"],
                cases=rows,summary={k:summarize(rows,k=="three") for k in ("three","four")},
                scope="Six paired station 02 comparisons. Each schedule retains its own station 01 nominal "
                      "rating after 10% loss. One-way structural estimates and separate rigid dwell checks.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
