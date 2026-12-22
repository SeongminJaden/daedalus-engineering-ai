"""Refine the governing long-clone shelf structural trace at fixed feedback cadence."""
import json

from . import embodiment_cartesian_shelf_structure as structure

SOURCE = ("embodiment-cartesian-shelf-structure-v1.json",
          "5b1b8ae680c4c464a09eb72910ab038d5fa036c608ceb295ef1d2f2ddd88575a")
METRICS = ("peak_stress_pa","tip_displacement_m")


def verify_peaks(run):
    for index, metric in enumerate(METRICS, start=2):
        witness = run["peaks"].get(metric)
        if witness is None and not run["samples"] and run["failure"]:
            continue
        peak = max(run["samples"],key=lambda row:row[index])
        if [witness["time_s"],witness["side"],witness[metric]] != [peak[0],peak[1],peak[index]]:
            raise ValueError("Structural peak does not match sampled witness")


def differences(coarse, fine):
    rows = {}
    for metric in METRICS:
        if not (coarse["peaks"].get(metric) and fine["peaks"].get(metric)) or coarse["failure"] or fine["failure"]:
            rows[metric] = None
            continue
        a, b = coarse["peaks"][metric], fine["peaks"][metric]
        rows[metric] = dict(value_change=b[metric]-a[metric],time_change_s=b["time_s"]-a["time_s"],
                            coarse_side=a["side"],fine_side=b["side"])
    return dict(coarse_hz=coarse["plant_hz"],fine_hz=fine["plant_hz"],metrics=rows)


def study():
    base = structure.base
    load = base.retime.policy.segments.load
    digest = base.retime.policy.learned.bc._digest
    parent = load(*SOURCE)
    if parent["sources"][structure.SOURCE[0]] != structure.SOURCE[1] or parent["sources"][base.retime.SOURCE[0]] != base.retime.SOURCE[1]:
        raise ValueError("Changed ancestry")
    motion = load(*structure.SOURCE)
    frozen = load(*base.retime.SOURCE)
    case, = (c for c in parent["cases"] if c["forearm_delta_m"] == .02 and c["policy"] == "clone")
    source_case, = (c for c in motion["cases"] if c["record_id"]==case["record_id"] and c["policy"]=="clone")
    route, = (r for r in frozen["records"] if r["record_id"]==case["record_id"])
    trial = route["policies"]["clone"]
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    if (digest(arm.model_dump(mode="json")) != case["design_sha256"] or digest(trial) != case["reference_sha256"]
        or case["task_id"] != structure.slowing.shelf.SHELF_ID or structure.section(arm)!=case["beam"]):
        raise ValueError("Changed shelf geometry, beam or policy path")
    original, = (t for t in case["trials"] if t["multiplier"]==2)
    baseline, = (t for t in source_case["trials"] if t["multiplier"]==2)
    dt = original["segment_s"]
    previous = original["runs"]
    if dt!=baseline["segment_s"] or [r["plant_hz"] for r in previous]!=[400,800]:
        raise ValueError("Unexpected duration or rates")
    for run, feedback in zip(previous,baseline["runs"],strict=True):
        verify_peaks(run)
        if digest(feedback)!=run["source_run_sha256"]:
            raise ValueError("Changed feedback baseline")
    call = base.replay(arm,trial,dt,1600,hold_acceleration=structure.slowing.shelf.position.position_acceleration)
    result = structure.replay(arm,trial,dt,call,case["beam"])
    verify_peaks(result)
    comparison = []
    for run in [*previous,result]:
        comparison.append({**{k:v for k,v in run.items() if k!="samples"},"sample_count":len(run["samples"])})
    return dict(schema="daedalus.cartesian_shelf_peak_refinement.v1",sources={**parent["sources"],SOURCE[0]:SOURCE[1]},
                case={k:v for k,v in case.items() if k!="trials"},segment_s=dt, multiplier=2,control_hz=40,
                phase=0,comparisons=comparison,changes=[differences(previous[0],previous[1]),differences(previous[1],result)],
                samples_columns=parent["samples_columns"],refined_samples=result["samples"],refined_feedback=call,
                scope="One previously observed governing shelf case. Applied torque recomputed from the same feedback law "
                      "on each plant clock, causal states carried. Finite-grid differences only; no continuous peak or vibration bound.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,allow_nan=False,separators=(",",":")))
