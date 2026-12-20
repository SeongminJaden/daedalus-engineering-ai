"""Apply one four-update adoption policy on both development stations and grid origins."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from .embodiment_fixture_section_ramp import run_case, STRUCTURE_SHA, HALF_SHA, ref, record
from .embodiment_fixture_section_early_structure import ZERO_SHA, TRACE_SHA
from .embodiment_fixture_section_ramp_phases import RAMP_SHA

MISSING = (("panel_rows-01",0.), ("panel_rows-02",0.), ("panel_rows-02",.5))
SUPPORT = 1_800_000.


def simulate(cell):
    return run_case(4, task_id=cell[0],velocity_phase=cell[1])


def metrics(run, structure):
    low, high = structure["minimum_nm_rad"], structure["maximum_nm_rad"]
    return dict(status=run["status"], dwell=run["criterion"], clip_counts=run["clip_counts"],
                transfer_rms_m=run["transfer_position_rms_m"], peak_requested_nm=run["peak_requested_nm"],
                at_4s=run["at_4s"],minimum_stiffness_nm_rad=low,maximum_stiffness_nm_rad=high,
                support_passes=bool(structure["finite_solution"] and low<=SUPPORT and (high is None or SUPPORT<=high)))


def study():
    previous = ref.frozen("embodiment-fixture-section-ramp-v1.json", RAMP_SHA)
    structural = ref.frozen("embodiment-fixture-section-early-structure-v1.json", STRUCTURE_SHA)
    archived = {0.:ref.frozen("embodiment-fixture-section-early-hold-v1.json",ZERO_SHA),
                .5:ref.frozen("embodiment-fixture-section-early-phase-v1.json",HALF_SHA)}
    trace = ref.frozen("embodiment-fixture-section-trace-v1.json",TRACE_SHA)
    digest=hashlib.sha256()
    for row in trace["states"][:98]:
        record(digest,[*divmod(row["tick"],2),*[row[k] for k in ("q_rad","velocity_rad_s","acceleration_rad_s2","applied_nm")]])
    prefixes={"panel_rows-01":previous["immediate"]["prefix_sha256"],"panel_rows-02":digest.hexdigest()}
    with ProcessPoolExecutor(max_workers=2) as pool:
        ramps=dict(zip(MISSING,pool.map(simulate,MISSING),strict=True))
    ramps["panel_rows-01",.5] = previous["ramp"]
    cases = []
    for (task,phase),ramp in sorted(ramps.items()):
        old,=(r["early_only"] for r in archived[phase]["cases"] if r["task_id"]==task)
        base,=(r for r in structural["cases"] if (r["task_id"],r["velocity_phase"])==(task,phase))
        if (ramp["prefix_sha256"]!=prefixes[task] or ramp["prefix_count"]!=98 or
                ramp["run"]["fit"]!=old["fit"] or ramp["task_sha256"]!=base["task_sha256"]):
            raise ValueError("Pre-update state, applied torque, task or estimator evidence differs")
        cases.append(dict(task_id=task, velocity_phase=phase, prefix_sha256=prefixes[task], matched_prefix_ticks=98,
                          raw_history_sha256=old["fit"]["raw_history_sha256"],sample_count=ramp["sample_count"],
                          reused_ramp=(task,phase) not in MISSING,
                          immediate=metrics(old,base["structure"]),ramp=metrics(ramp["run"],ramp["structure"])))
    return dict(schema="daedalus.fixture_section_ramp_matrix.v1", source_sha256=[RAMP_SHA,STRUCTURE_SHA,ZERO_SHA,HALF_SHA,TRACE_SHA],
                support_nm_rad=SUPPORT, budget_m=structural["budget_m"],cases=cases,
                scope="Uniform four-update policy, at both velocity grid origins for two synthetic development "
                      "tasks. Sampled one-way beam and rigid dwell evaluations are separate.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
