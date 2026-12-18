"""Evaluate the fixed two-update rule on common origins at both development stations."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_refit_cross import PHASES, ROOT, ROLES, run, summary
from .embodiment_task_family import digest

FIRST = "panel_rows-01"
SECOND = "panel_rows-02"
ARCHIVE_SHA256 = "31ee4a09e372004e3136b27a23bc1ac215f271942683db3cdbd3b3592cfbceb6"
RULE = dict(initial_model_kg=.5,early_update_tick=13,early_completed_intervals=12,
            hold_update_tick=192,hold_completed_intervals=48,controller_hz=96,plant_rk4_hz=192,
            observation_delay_updates=1,position_grid_step_rad="2*pi/4096",position_phase=0.,
            velocity_step_rad_s=.01,velocity_phases=[0.,.5],hold_phase="same as early",
            fit="bounded scalar midpoint inverse-dynamics least squares; fixed tool-local COM",
            unavailable_fit="retain preceding model and record failure",transfer_s=2.,hold_s=2.,
            score_hz=48,dwell_s=.25,position_limit_m=.0005,speed_limit_m_s=.001)
RULE_SHA256 = "e2cb5c51d26bdf59d63a4bad1d58807198c99aadc8b8df3f10bf65cab1dcaafd"


def load_second():
    raw = (ROOT/"embodiment-fixture-refit-cross-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError("Frozen second-station archive digest mismatch")
    archive=json.loads(raw)
    if archive["task_id"]!=SECOND or archive["split"]!="development":
        raise ValueError("Expected second development station")
    return [dict(r,task_id=SECOND,source="frozen_second_station") for r in archive["cases"]
            if r["early_velocity_phase"]==r["hold_velocity_phase"]]


def first(key):
    role,p=key
    if role not in ROLES or p not in PHASES:
        raise ValueError("Only the two frozen arms and common origins are eligible")
    row=run((role,True),early_phase=p,hold_phase=p,task_id=FIRST)
    return dict(summary(p,p,row),task_id=FIRST,source="first_station_replay")


def aggregate(rows):
    expected={(station,role,p) for station in (FIRST,SECOND) for role in ROLES for p in PHASES}
    keys={(r["task_id"],r["role"],r["early_velocity_phase"]) for r in rows}
    if keys!=expected or len(rows)!=len(expected) or any(r["early_velocity_phase"]!=r["hold_velocity_phase"] for r in rows):
        raise ValueError("Eight distinct common-origin development cases required")
    result=[]
    for role in ROLES:
        group=[r for r in rows if r["role"]==role]
        if len({r["design_sha256"] for r in group})!=1:
            raise ValueError("Design identity changed between stations")
        result.append(dict(role=role,passed=sum(r["passed_sampled_task"] for r in group),assigned=len(group),
                           worst_transfer_position_rms_m=max(r["transfer_position_rms_m"] for r in group),
                           worst_transfer_orientation_rms_rad=max(r["transfer_orientation_rms_rad"] for r in group),
                           peak_requested_nm=max(max(r["peak_requested_nm"]) for r in group)))
    return result


def study():
    if digest(RULE)!=RULE_SHA256:
        raise ValueError("Modified two-update protocol")
    rows=load_second()
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(first,[(r,p) for r in ROLES for p in PHASES]))+rows
    return dict(schema="daedalus.fixture_refit_stations.v1",split="development",rule=RULE,rule_sha256=RULE_SHA256,
                second_station_sha256=ARCHIVE_SHA256,cases=rows,by_design=aggregate(rows),
                scope="Two related synthetic development stations and two common origins per arm. No ranking or reserved evaluation.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
