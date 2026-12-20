"""Screen support ratings and schedule tradeoffs on the four frozen development trajectories per reading."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json

from .embodiment_fixture_section_adoption import READINGS, EFFECTIVE, NOMINAL, SOURCE, assess, ref, measure
from .embodiment_fixture_section_support_tolerance import screen

THREE_SHA="5e4d838758d1c0a7106faa432568faf8093908ad1986b537db646f114af2b63c"
LABELS=("one_update","two_updates","three_updates","four_updates")
BUDGET=1e-6
BAND=1e-9


def recover(cell):
    updates,reading=cell
    case=measure(5.9,controller_wall_mm=reading,velocity_phase=0.,support=EFFECTIVE,adoption_updates=updates)
    return cell,case


def sensitivity(peak):
    margin=Fraction(BUDGET)-Fraction(peak)
    return dict(nominal_margin_m=float(margin), lower_margin_m=float(margin-Fraction(BAND)),
                upper_margin_m=float(margin+Fraction(BAND)),
                status="passes_band" if margin>=Fraction(BAND) else
                       "fails_band" if margin < -Fraction(BAND) else "changes_within_band")


def study():
    source=ref.frozen("embodiment-fixture-section-adoption-three-v1.json",THREE_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    frozen={row["indicated_mm"]:row for row in source["cases"]}
    prior={r["indicated_mm"]:r["zero"] for r in matrix["cases"] if r["actual_mm"]==5.9}
    intervals={(4,r):prior[r]["stiffness_interval_nm_rad"] for r in READINGS}
    with ProcessPoolExecutor(max_workers=2) as pool:
        for (n,reading),case in pool.map(recover,[(n,r) for n in (1,2,3) for r in READINGS]):
            actual=assess(case,prior[reading])
            if json.loads(json.dumps(actual))!=frozen[reading][LABELS[n-1]]:
                raise ValueError("Recovered stiffness interval replay differs from frozen run")
            model=case["outcome"]["structure"]
            intervals[n,reading]=(model["minimum_nm_rad"],model["maximum_nm_rad"])
    rows=[]
    for n,label in enumerate(LABELS,1):
        cases=[]
        for reading in READINGS:
            run=frozen[reading][label]
            lo,hi=intervals[n,reading]
            if lo!=run["required_stiffness_nm_rad"]:
                raise ValueError("Archived lower stiffness bound differs")
            peak=run["peaks"]["displacement_m"]["displacement_m"]
            cases.append(dict(indicated_mm=reading,stiffness_interval_nm_rad=[lo,hi],
                              peak_displacement_m=peak,transfer_rms_m=run["transfer_rms_m"],
                              terminal_m=run["terminal"]["position_norm_m"],sensitivity=sensitivity(peak)))
        sizing=screen({str(r):intervals[n,r] for r in READINGS},NOMINAL,.1)
        rows.append(dict(updates=n,cases=cases,sizing=sizing,
                         worst_transfer_rms_m=max(c["transfer_rms_m"] for c in cases),
                         worst_terminal_m=max(c["terminal_m"] for c in cases)))
    return dict(schema="daedalus.fixture_section_adoption_design.v1",split="development",
                task_id=source["task_id"],source_sha256=[THREE_SHA,SOURCE],budget_m=BUDGET,
                effective_stiffness_nm_rad=EFFECTIVE,illustrative_peak_error_band_m=BAND,schedules=rows,
                scope="Frozen station 01, zero origin and two discrete wall readings. One- through three-update "
                      "replays recover both stiffness endpoints. Rating calculations cover 0 to 10% loss. "
                      "The additive peak-displacement perturbation at the original support is a sensitivity "
                      "calculation, not a measured error bound or an extra stiffness-sizing requirement.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
