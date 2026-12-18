"""Cross two archived coarse payload fits with two frozen arms at hold onset."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math

from .embodiment_encoder_pair import COM, PATH_SHA256, ROOT, phases, predict, qualified_designs, replay

PAIR_SHA256 = "e8a9fd3049e1ae7c8c39acc84ae4ecabe95c88a1c3d73335aa9fdca986a100a9"
ROLES = ("candidate","baseline")


def source():
    raw = (ROOT/"embodiment-encoder-pair-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PAIR_SHA256:
        raise ValueError("Paired fit archive digest mismatch")
    return {r["role"]:r for r in json.loads(raw)["cases"]}


def equivalent(actual, expected):
    """Compare the entire archived transfer summary, including signed boundary pose and clip counts."""
    if isinstance(expected,dict):
        return isinstance(actual,dict) and actual.keys()==expected.keys() and all(equivalent(actual[k],v) for k,v in expected.items())
    if isinstance(expected,list):
        return isinstance(actual,list) and len(actual)==len(expected) and all(equivalent(a,b) for a,b in zip(actual,expected))
    if isinstance(expected,float):
        return isinstance(actual,(float,int)) and math.isclose(actual,expected,rel_tol=0.,abs_tol=1e-11)
    return actual==expected


def cell(role, mass_source, prior, run, transfer, hold):
    return dict(arm=role,mass_source=mass_source,source="archived" if role==mass_source else "replayed",
                design_sha256=prior[role]["design_sha256"],mass_kg=prior[mass_source]["estimation"]["mass_kg"],
                transfer_matches_archive=equivalent(transfer,prior[role]["transfer"]),transfer=transfer,hold=hold,
                status=run["status"],elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],
                clip_counts=run["clip_counts"],minimum_torque_margin_nm=run["minimum_torque_margin_nm"])


def off_diagonal(role):
    prior = source()
    mass_source = next(source_role for source_role in ROLES if source_role!=role)
    mass = prior[mass_source]["estimation"]["mass_kg"]
    _, choice, arm, design = next(row for row in qualified_designs() if row[0]==role)
    if choice["design_sha256"]!=prior[role]["design_sha256"] or mass is None:
        raise ValueError("Frozen design and a fitted comparison mass are required")
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,predictor=predict,
                 actual_payload_kg=.55,terminal_hold_updates=96,hold_model_payload_kg=mass)
    transfer,hold = phases(arm,design,run)
    return cell(role,mass_source,prior,dict(**run,clip_counts=run["clip_steps"],
                minimum_torque_margin_nm=10.-max(run["peak_requested_nm"])),transfer,hold)


def effects(cells):
    def difference(left,right):
        if not all(row["transfer_matches_archive"] and row["hold"]["at_3s"] is not None for row in (left,right)):
            return None
        return right["hold"]["at_3s"]["position_norm_m"]-left["hold"]["at_3s"]["position_norm_m"]
    grid = {(r["arm"],r["mass_source"]):r for r in cells}
    return dict(baseline_minus_candidate_arm_m={m:difference(grid["candidate",m],grid["baseline",m]) for m in ROLES},
                baseline_minus_candidate_fit_m={a:difference(grid[a,"candidate"],grid[a,"baseline"]) for a in ROLES})


def study():
    prior = source()
    cells = [cell(role,role,prior,prior[role],prior[role]["transfer"],prior[role]["hold"]) for role in ROLES]
    with ProcessPoolExecutor(max_workers=2) as pool:
        cells.extend(pool.map(off_diagonal,ROLES))
    return dict(schema="daedalus.mass_swap.v1",paired_fit_sha256=PAIR_SHA256,path_sha256=PATH_SHA256,
                physical_payload_kg=.55,payload_center_tool_m=COM,transfer_model_kg=.5,transfer_s=2.,hold_s=1.,
                limits_nm=[10.]*6,controller_hz=96,plant_hz=192,score_hz=48,cases=cells,
                terminal_position_effects=effects(cells),
                scope="Both hold models receive the assigned fit at t=2 s. Arm comparisons include different initial "
                      "hold states reached by tracking the same transfer. Transfers are checked against that arm's archived summaries.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
