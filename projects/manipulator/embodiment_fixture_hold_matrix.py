"""Complete eight assigned development holds with two new baseline row-02 continuations."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_baseline_hold import CANDIDATE_HOLD_SHA, contrast
from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_phase_hold import verify_transfer
from .embodiment_fixture_second_hold import TASK, threshold_history
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_wrench import frozen
from .embodiment_hold_dwell import dwell

BASELINE_FIRST="03c8a8764f7109a79e1a203dc834987b16b4ede5f18edf267a2321080d77c96b"
CANDIDATE_SECOND="c6a0080ab5d39b2bd44ee3c720e22856114ea20491e5efdef5fa7cec78dc515b"
TRANSFER_MATRIX="568242a8df3546c01c018481a4d36fbc989e70fa34bf2aca2f7264c8738b066c"


def trial(phase):
    if phase not in (0.,.5):
        raise ValueError("Expected zero or half-step origin")
    return case("task_jacobian",role="baseline",task_id=TASK,include_hold=True,
                early_fit=(INTERVALS,estimate_delayed if phase==0. else fit_shifted))


def summarize(task,role,row):
    samples=row["hold_samples"]
    verdict=dwell(samples)
    if verdict!=row["criterion"]:
        raise ValueError("Archived dwell differs from sampled observations")
    evidence=threshold_history(samples)
    return dict(task_id=task,role=role,velocity_phase=row["velocity_phase"],completion=row["status"],
                hold_samples=len(samples),criterion=verdict,**evidence,at_4s=row["at_4s"])


def study():
    transfer=frozen("embodiment-fixture-phase-matrix-v1.json",TRANSFER_MATRIX)
    if transfer["split"]!="development":
        raise ValueError("Unexpected transfer control")
    arms={}
    digests={}
    for task,role,name,sha in (("panel_rows-01","candidate","phase-hold",CANDIDATE_HOLD_SHA),
                               ("panel_rows-01","baseline","baseline-hold",BASELINE_FIRST),
                               (TASK,"candidate","second-hold",CANDIDATE_SECOND)):
        document=frozen("embodiment-fixture-"+name+"-v1.json",sha)
        if (document["split"],document["task_id"],document["role"])!=("development",task,role):
            raise ValueError("Unexpected continuation")
        arms[task,role]=document["cases"]
        digests[name]=sha
    phases=(0.,.5)
    new=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for phase,key,row in zip(phases,("zero","half"),pool.map(trial,phases),strict=True):
            verify_transfer(transfer["second_baseline"][key],row)
            new.append(dict(velocity_phase=phase,**row))
    arms[TASK,"baseline"]=new
    rows=[]
    comparisons=[]
    for task in ("panel_rows-01",TASK):
        for p in phases:
            pair={}
            for role in ("candidate","baseline"):
                r,=(x for x in arms[task,role] if x["velocity_phase"]==p)
                rows.append(summarize(task,role,r))
                pair[role]=r
            comparisons.append(dict(task_id=task,**contrast(pair["baseline"],pair["candidate"])))
    return dict(schema="daedalus.fixture_hold_matrix.v1",split="development",archived_holds_sha256=digests,
                transfer_matrix_sha256=TRANSFER_MATRIX,second_baseline=new,rows=rows,comparisons=comparisons,
                assigned=len(rows),confirmed=sum(r["criterion"]["ever_qualified"] for r in rows),
                observed_exits=sum(len(r["observed_exits_s"]) for r in rows),
                scope="Two new baseline row-02 continuations plus six frozen holds. Original Cartesian endpoints "
                      "and 48 Hz dwell checks, one prior mass fit. Eight related synthetic development conditions; "
                      "no reserved assessment or continuous-time dwell guarantee.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
