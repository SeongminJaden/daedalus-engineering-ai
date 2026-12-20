"""Recover the two matched-reading station 02 intervals and reconcile previous low-reading evidence."""
import json
from . import embodiment_fixture_section_wall_recovery as recovery

LOW_SHA="e64af804b87b8d82a8f11488e9b69d302e916c23c999b9dd9a88bab7876a5ba6"


def reconcile(prior,current):
    for key in ("task_sha256","source_sha256","actual_mm","updates","nominal_nm_rad","resized_effective_nm_rad",
                "original_effective_nm_rad","loss_fraction","budget_m","required_effective_margin_nm_rad"):
        if prior[key]!=current[key]:
            raise ValueError("Incompatible original or resized replay configurations")
    expected={(r,p) for r in (5.88,5.90,5.92) for p in (0.,.5)}
    records=[]
    for study,reading in ((prior,5.88),(current,5.90)):
        keys={(r["indicated_mm"],r["velocity_phase"]) for r in study["cases"]}
        if study["indicated_mm"]!=reading or len(study["cases"])!=2 or keys!={(reading,0.),(reading,.5)}:
            raise ValueError("Duplicate, missing or mislabeled recovered cases")
        records.extend(study["cases"])
    assessed={(r["indicated_mm"],r["velocity_phase"]) for r in records if r["passes_resized_support"] is not None}
    return dict(current,schema="daedalus.fixture_section_wall_recovery_matched.v1",prior_low_sha256=LOW_SHA,
                remaining_unassessed_cases=sorted(expected-assessed),
                assessed_support_verdicts=[dict(indicated_mm=r["indicated_mm"],velocity_phase=r["velocity_phase"],
                                                 passes=r["passes_resized_support"]) for r in records])


def study():
    prior=recovery.ref.frozen("embodiment-fixture-section-wall-recovery-v1.json",LOW_SHA)
    return reconcile(prior,recovery.study(reading=5.90))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
