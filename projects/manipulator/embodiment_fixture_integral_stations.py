"""Frozen integrated estimator replication across both development stations."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_integral import CONTROL_SHA256, compare
from .embodiment_fixture_refit_stations import FIRST, SECOND, ROLES, PHASES, ROOT, RULE_SHA256, run
from .embodiment_task_family import digest

FIRST_SHA256 = "396c3b3ad73822cbc1f9513b15c111ca736411bffc6010393f73e621b8651184"
RULE = dict(base_rule_sha256=RULE_SHA256,early_estimator="unchanged intervalwise",
            hold_estimator="duration-weighted mean of residual and mass sensitivity per joint before scalar least squares",
            minimum_sensitivity_nm_per_kg=.001,mass_bounds_kg=[0.,2.],hold_intervals=48,
            update_ticks=[13,192],velocity_origins=list(PHASES),position_origin=0.)
INTEGRAL_RULE_SHA256 = "c6270cc74b11dea1bd8c07d9936d82901ae681139606718c75977f9b485b1a16"


def frozen(name,checksum):
    raw=(ROOT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=checksum:
        raise ValueError("Frozen study digest mismatch")
    return json.loads(raw)


def second_case(key):
    role,p=key
    archive=frozen("embodiment-fixture-refit-stations-v1.json",CONTROL_SHA256)
    prior=next(r for r in archive["cases"] if (r["role"],r["task_id"],r["early_velocity_phase"],r["hold_velocity_phase"])
               ==(role,SECOND,p,p))
    row=run((role,True),early_phase=p,hold_phase=p,task_id=SECOND,sum_over_time=True,
            expected_prehold_sha256=prior["hold_fit"]["raw_history_sha256"])
    return dict(task_id=SECOND,**compare(prior,row))


def summarize(rows):
    expected={(t,r,p) for t in (FIRST,SECOND) for r in ROLES for p in PHASES}
    if len(rows)!=len(expected) or {(r["task_id"],r["role"],r["velocity_phase"]) for r in rows}!=expected:
        raise ValueError("Eight distinct development cells required")
    result = {}
    for label in ("intervalwise","integrated"):
        cases=[r[label] for r in rows]
        terminals=[c["at_4s"] for c in cases if c["at_4s"] is not None]
        result[label]=dict(assigned=len(cases),passed=sum(c["passed_sampled_task"] for c in cases),
             terminal_observations=len(terminals),worst_terminal_position_m=max((t["position_norm_m"] for t in terminals),default=None),
             worst_terminal_orientation_rad=max((t["angle_rad"] for t in terminals),default=None),
             peak_requested_nm=max(max(c["peak_requested_nm"]) for c in cases))
    delays=[]
    for row in rows:
        a,b=[row[k]["criterion"]["first_confirmed_s"] for k in ("intervalwise","integrated")]
        delta=None if a is None or b is None else b-a
        delays.append(dict(task_id=row["task_id"],role=row["role"],phase=row["velocity_phase"],
                           original_confirmation_s=a,integrated_confirmation_s=b,change_s=delta))
    observed=[r["change_s"] for r in delays if r["change_s"] is not None]
    result["paired_latency"]=dict(cells=delays,matched=len(observed),
                                  mean_change_s=sum(observed)/len(observed) if observed else None)
    return result


def study():
    if digest(RULE)!=INTEGRAL_RULE_SHA256:
        raise ValueError("Integrated protocol digest mismatch")
    first=frozen("embodiment-fixture-integral-v1.json",FIRST_SHA256)
    rows=[dict(task_id=FIRST,**r) for r in first["cases"]]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows.extend(pool.map(second_case,[(r,p) for r in ROLES for p in PHASES]))
    return dict(schema="daedalus.fixture_integral_stations.v1",split="development",first_station_sha256=FIRST_SHA256,
                original_controls_sha256=CONTROL_SHA256,integrated_rule=RULE,integrated_rule_sha256=INTEGRAL_RULE_SHA256,
                aggregate=summarize(rows),cases=rows)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
