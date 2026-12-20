"""Two heavy-arm development stations under a shared half-bin velocity origin."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import hashlib
import json
from .embodiment_fixture_section_early_hold import record,verify,SECTIONS,ref,trial

ZERO_SHA="5635a528e515d3d8acf8353561cf2597fd06ca720c3ae8653a1a5ee24bacb07b"


def run_cell(cell, *, phase=.5, three_quarter_early=False):
    task,early=cell
    digest=hashlib.sha256()
    ticks=0
    def observe(i,sub,q,v,a,tau):
        nonlocal ticks
        if i<192:
            record(digest,[i,sub,q.tolist(),v.tolist(),a.tolist(),tau.tolist()])
            ticks+=1
    run=trial(SECTIONS[-1],task_id=task,predictor_uses_plant=True,torque_uses_plant=True,estimator_uses_plant=True,
              retain_early_mass=early,velocity_phase=phase,three_quarter_early=three_quarter_early,plant_sample=observe)
    return run,digest.hexdigest(),ticks


def study():
    zero=ref.frozen("embodiment-fixture-section-early-hold-v1.json",ZERO_SHA)
    tasks=("panel_rows-01","panel_rows-02")
    cells=list(product(tasks,(False,True)))
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs=dict(zip(cells,pool.map(run_cell,cells),strict=True))
    cases=[]
    for task in tasks:
        z,=(c for c in zero["cases"] if c["task_id"]==task)
        b,h,n=runs[task,False]
        e,j,m=runs[task,True]
        verify(e,b,j,h)
        if (n,m)!=(384,384) or b["fit"]["raw_history_sha256"]!=z["early_only"]["fit"]["raw_history_sha256"]:
            raise ValueError("Missing transfer evidence or different raw initial estimator inputs")
        cases.append(dict(task_id=task,prehold_sha256=h,identical_transfer_samples=n,blend=b,early_only=e,
                          zero_origin_dwell={k:z[k]["criterion"]["ever_qualified"] for k in ("blend","early_only")}))
    return dict(schema="daedalus.fixture_section_early_phase.v1",source_sha256=ZERO_SHA,split="development",
                velocity_phase=.5,plant_section_mm=SECTIONS[-1],cases=cases,
                scope="Matched heavy geometry in plant, estimator, predictor and torque model. Velocity quantization "
                      "origin shifted only in the delayed estimator observations. Both policies share the same "
                      "early fit; only the blend uses the additional hold-onset window. No oracle or reserved scoring.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
