"""Continue both candidate row-02 transfers through the declared stationary dwell."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_phase_hold import verify_transfer
from .embodiment_fixture_phase_matrix import SECOND_SHA
from .embodiment_fixture_second_phase import TASK
from .embodiment_fixture_slope_tracking import ROLE, case
from .embodiment_fixture_wrench import frozen
from .embodiment_hold_dwell import POSITION_LIMIT_M, SPEED_LIMIT_M_S, dwell


def threshold_history(samples):
    previous=None
    failing=[]
    exits=[]
    for row in samples:
        limits=[]
        if row["position_norm_m"]>POSITION_LIMIT_M:
            limits.append("position")
        if row["speed_m_s"]>SPEED_LIMIT_M_S:
            limits.append("speed")
        if limits:
            failing.append(dict(tick=row["tick"],time_s=row["time_s"],limits=limits))
            if previous is not None and previous==(row["tick"]-1,True):
                exits.append(row["time_s"])
        previous=(row["tick"],not limits)
    return dict(failing_samples=failing,observed_exits_s=exits)


def trial(phase):
    if phase not in (0.,.5):
        raise ValueError("Expected zero or half-step origin")
    return case("task_jacobian",role=ROLE,task_id=TASK,include_hold=True,
                early_fit=(INTERVALS,estimate_delayed if phase==0. else fit_shifted))


def study():
    transfer=frozen("embodiment-fixture-second-phase-v1.json",SECOND_SHA)
    if (transfer["task_id"],transfer["role"],transfer["split"])!=(TASK,ROLE,"development"):
        raise ValueError("Unexpected development control")
    cases=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for phase,key,row in zip((0.,.5),("zero","half"),pool.map(trial,(0.,.5)),strict=True):
            verify_transfer(transfer[key],row)
            if dwell(row["hold_samples"])!=row["criterion"]:
                raise ValueError("Dwell replay differs")
            cases.append(dict(velocity_phase=phase,**row,**threshold_history(row["hold_samples"])))
    return dict(schema="daedalus.fixture_second_hold.v1",split="development",task_id=TASK,role=ROLE,
                archived_transfer_sha256=SECOND_SHA,position_limit_m=POSITION_LIMIT_M,speed_limit_m_s=SPEED_LIMIT_M_S,
                score_hz=48,dwell_s=.25,transfer_s=2.,hold_s=2.,cases=cases,
                scope="Exploratory rigid candidate hold on the original row-02 endpoint. Keep the tick-49 mass "
                      "fit through the entire hold. Exits and dwell use observed samples, including the "
                      "transfer endpoint. No interpolation between samples or further estimation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
