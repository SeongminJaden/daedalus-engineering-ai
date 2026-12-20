"""Replicate the heavy-plant estimator geometry intervention at the first development station."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from .embodiment_fixture_section_estimator import SECTIONS, trial, ref, assess, compare

SOURCE="c9c213fa72622dc1302d1a7ff26c789d3029a9f888747c03705a28a526174df8"
TASK="panel_rows-01"


def replay(heavy_estimator):
    digest=hashlib.sha256()
    ticks=0
    def record(i,sub,q,v,a,tau):
        nonlocal ticks
        if i>=49:
            return
        digest.update(json.dumps([i,sub,q.tolist(),v.tolist(),a.tolist(),tau.tolist()],
                                 separators=(",",":"),allow_nan=False).encode()+b"\n")
        ticks+=1
    run=trial(SECTIONS[-1],predictor_uses_plant=True,torque_uses_plant=True,estimator_uses_plant=heavy_estimator,
              task_id=TASK,plant_sample=record)
    return dict(estimator_section_mm=SECTIONS[-1 if heavy_estimator else 0],preupdate_samples=ticks,
                preupdate_trace_sha256=digest.hexdigest(),run=run)


def study():
    original=ref.frozen("embodiment-fixture-section-estimator-v1.json",SOURCE)
    _,task,design=ref.inputs("candidate",TASK)
    with ProcessPoolExecutor(max_workers=2) as pool:
        before,after=pool.map(replay,(False,True))
    if before["preupdate_trace_sha256"]!=after["preupdate_trace_sha256"] or before["preupdate_samples"]!=after["preupdate_samples"]:
        raise ValueError("Plant histories differ before estimator intervention")
    for cell in (before,after):
        cell["assessment"]=assess(cell["run"],original["physical_payload_kg"])
    reached=all(c["run"]["fit"] is not None for c in (before,after))
    return dict(schema="daedalus.fixture_section_replication.v1",source_sha256=SOURCE,split=task["split"],task_id=TASK,
                task_sha256=task["task_sha256"],reference_design_sha256=design["design_sha256"],velocity_phase=0.,
                physical_payload_kg=original["physical_payload_kg"],plant_section_mm=SECTIONS[-1],
                reference_estimator=before,heavy_estimator=after,matched_preupdate_states=True,
                paired=compare(before["run"],after["run"]) if reached else None,
                row02_paired=original["paired"],scope="Two frozen estimator geometries on the same heavy plant, predictor "
                "and torque model; preset development row-01 trajectory. Failed or unreached endpoints remain missing.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
