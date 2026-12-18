"""Complete the eight development cells under the previously fixed 50:50 rule."""
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, product
import json

from .embodiment_fixture_refit_blend import CELLS, FIRST_SHA, SECOND_SHA, compare, development_trial
from .embodiment_fixture_wrench import frozen

CONTROL_SHA="068988b75b246585177e470c5cce428225ec004075237ddc81397d03092a3402"
ALL=tuple(product(("panel_rows-01","panel_rows-02"),("baseline","candidate"),(0.,.5)))
NEW=tuple(k for k in ALL if k not in CELLS)
PROTOCOLS=("early_only","blended","late_only")
METRICS=("position_norm_m","angle_rad")


def summarize(rows):
    def identity(row):
        return {k:row[k] for k in ("task_id","role","velocity_phase")}
    summaries={}
    for mode in PROTOCOLS:
        complete=[r for r in rows if r[mode]["at_4s"] is not None]
        worst={}
        for metric in METRICS:
            row=max(complete,key=lambda r:r[mode]["at_4s"][metric],default=None)
            worst[metric]=None if row is None else dict(value=row[mode]["at_4s"][metric],**identity(row))
        summaries[mode]=dict(assigned=len(rows),complete=len(complete),
                             dwell_passes=sum(r[mode]["criterion"]["ever_qualified"] for r in rows),worst=worst)
    pairs=[]
    for a,b in combinations(PROTOCOLS,2):
        valid=[r for r in rows if all(r[m]["at_4s"] is not None for m in (a,b))]
        delta=[dict(**identity(r),**{k:r[b]["at_4s"][k]-r[a]["at_4s"][k] for k in METRICS}) for r in valid]
        pairs.append(dict(before=a,after=b,paired_endpoints=len(valid),changes=delta,
                          increased={k:sum(r[k]>0 for r in delta) for k in METRICS},
                          lost_dwell=sum(r[a]["criterion"]["ever_qualified"] and not r[b]["criterion"]["ever_qualified"]
                                         for r in rows)))
    return dict(protocols=summaries,paired=pairs)


def study():
    prior=frozen("embodiment-fixture-refit-blend-v1.json",CONTROL_SHA)
    controls={task:frozen(name,sha) for task,name,sha in (
        ("panel_rows-01","embodiment-fixture-refit-first-v1.json",FIRST_SHA),
        ("panel_rows-02","embodiment-fixture-refit-matrix-v1.json",SECOND_SHA))}
    results={(r["task_id"],r["role"],r["velocity_phase"]):r for r in prior["cases"]}
    if set(results)!=set(CELLS) or prior["split"]!="development" or (prior["early_weight"],prior["late_weight"])!=(.5,.5):
        raise ValueError("Unexpected frozen blend controls")
    with ProcessPoolExecutor(max_workers=6) as pool:
        for k,r in zip(NEW,pool.map(development_trial,NEW),strict=True):
            results[k]=compare(controls[k[0]],k,r)
    rows=[results[k] for k in ALL]
    return dict(schema="daedalus.fixture_blend_matrix.v1",split="development",cases=rows,
                reused_sha256=CONTROL_SHA,first_station_sha256=FIRST_SHA,second_station_sha256=SECOND_SHA,
                all_cases=summarize(rows),by_design={role:summarize([r for r in rows if r["role"]==role])
                                                    for role in ("baseline","candidate")},
                included_in_policy_scores=False,scope="Six new paired continuations and two frozen runs. "
                      "All three protocols share each cell's transfer and original target. Smaller endpoint "
                      "norms and observed 48 Hz dwell only. Two synthetic stations, no reserved evaluation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
