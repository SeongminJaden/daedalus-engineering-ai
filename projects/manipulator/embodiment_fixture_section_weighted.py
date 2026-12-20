"""A fixed 75/25 hold estimate, assessed against two frozen development controls."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from .embodiment_fixture_section_early_phase import ZERO_SHA,ref,run_cell

HALF_SHA="96025ebdb5514d50773618f1092b2f54c447018ccc9e866e61d0d66feaf40a61"


def replay(cell):
    task,phase=cell
    return run_cell((task,False),phase=phase,three_quarter_early=True)


def summarize(cases,policy):
    complete=[c for c in cases if c[policy]["at_4s"] is not None]
    result=dict(assigned=len(cases),complete=len(complete),dwell_passes=sum(c[policy]["criterion"]["ever_qualified"] for c in cases))
    for key in ("position_norm_m","angle_rad"):
        w=max(complete,key=lambda c:c[policy]["at_4s"][key],default=None)
        result["worst_"+key]=None if w is None else dict(task_id=w["task_id"],velocity_phase=w["velocity_phase"],value=w[policy]["at_4s"][key])
    return result


def study():
    sources={0.:ref.frozen("embodiment-fixture-section-early-hold-v1.json",ZERO_SHA),
             .5:ref.frozen("embodiment-fixture-section-early-phase-v1.json",HALF_SHA)}
    cells=list(product(("panel_rows-01","panel_rows-02"),(0.,.5)))
    cases=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for (task,phase),(r,digest,n) in zip(cells,pool.map(replay,cells),strict=True):
            c,=(row for row in sources[phase]["cases"] if row["task_id"]==task)
            if n!=384 or digest!=c["prehold_sha256"] or any(r[k]!=c["early_only"][k] for k in ("fit","at_2s","transfer_position_rms_m","transfer_orientation_rms_rad")):
                raise ValueError("Transfer differs from matched controls")
            if r["hold_fit"]["late_fit"]!=c["blend"]["hold_fit"]["late_fit"]:
                raise ValueError("Late observations or fitted mass differ")
            cases.append(dict(task_id=task,velocity_phase=phase,matched_samples=n,prehold_sha256=digest,weighted=r,
                              **{p:{k:c[p][k] for k in ("criterion","at_4s","hold_fit")} for p in ("early_only","blend")}))
    return dict(schema="daedalus.fixture_section_weighted.v1",split="development",source_sha256=[ZERO_SHA,HALF_SHA],
                early_weight=.75,late_weight=.25,cases=cases,summary={p:summarize(cases,p) for p in ("blend","weighted","early_only")},
                scope="Four prespecified heavy-geometry synthetic conditions, two stations and two velocity origins. "
                      "Fixed weights across all cases; no reserved or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
