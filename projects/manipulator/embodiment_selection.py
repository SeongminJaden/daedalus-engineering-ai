"""Freeze the minimum-mass feasible development design and the reference braking baseline."""
import argparse
from collections import defaultdict
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path

from .arm import build_arm, starting_sections
from .embodiment_demo import _unique_fields
from .embodiment_pilot import _digest
from .embodiment_policy import load_policy
from .embodiment_structure import forearm_screen
from .embodiment_tasks import ROOT, audit
from .startup_torque import _changed_forearm_length


MOTION = dict(dt_s=.1,hold_s=2.,position_tolerance_m=.005,speed_tolerance_rad_s=.05,
              required_consecutive=3,dynamic_limits_nm=[10.]*6,speed_limits_rad_s=[4.]*6,
              acceleration_limits_rad_s2=[8.]*6)


def select(path=ROOT/"embodiment-development-v1.jsonl"):
    ledger = audit()
    tasks = {t["demo_id"]:t for t in ledger["tasks"] if t["split"]=="development"}
    policy,_ = load_policy(ROOT/"embodiment-policy-v1.json")
    models = {}
    for wall in (2,3,4):
        sections = starting_sections()
        sections["forearm"] = replace(sections["forearm"],wall_thickness_m=wall/1000)
        ref = build_arm(sections)
        for delta in (-.02,0.,.02):
            arm = _changed_forearm_length(ref,delta)
            models[_digest(arm.model_dump(mode="json"))] = (wall,delta,arm.link("forearm").mass_kg(2700.),
                forearm_screen(arm,100.,1e6,5e-6))
    raw = Path(path).read_bytes()
    grouped = defaultdict(dict)
    ids = set()
    for line in raw.splitlines():
        row = json.loads(line,object_pairs_hook=_unique_fields)
        task = row["task"]
        name = task["demo_id"]
        if tasks.get(name)!=task or row["manifest_sha256"]!=ledger["manifest_sha256"]:
            raise ValueError("Unexpected task lineage or manifest")
        e = row["evaluation"]
        m = e["motion"]
        design = e["design_sha256"]
        if design not in models or m["design_sha256"]!=design:
            raise ValueError("Unknown or mixed design")
        wall,delta,mass,structure = models[design]
        if (m["split"]!="development" or m["demo_sha256"]!=task["content_sha256"]
                or m["policy_sha256"]!=policy["content_sha256"] or any(m[k]!=v for k,v in MOTION.items())
                or e["structure"]!=structure or m["forearm_change_m"]!=delta or e["wall_mm"]!=wall
                or mass!=e["forearm_mass_kg"] or e["density_kg_m3"]!=2700.):
            raise ValueError("Mixed protocol, policy, task or geometry")
        braking = m["braking"]
        if type(braking) is not bool or name in grouped[design,braking] or e["row_id"] in ids:
            raise ValueError("Duplicate or invalid controller/task record")
        run = _digest(["kinematic.v1",policy["content_sha256"],task["content_sha256"],design,.1,[4.]*6,[10.]*6])
        run = _digest(["constant_acceleration.v1",run,[8.]*6])
        if braking:
            run = _digest(["stopping_distance.v1",run])
        run = _digest(["final_hold.v1",run,2.])
        motion_id = _digest([_digest([run,.05,3,"settling.v1"]),[10.]*6,"sampled_id.v1"])
        pair = _digest([task["trajectory_group_id"],design,.1,2.,.05,3])
        if (m["source_run_id"]!=run or m["row_id"]!=motion_id or m["pair_id"]!=pair
                or e["row_id"]!=_digest(["wall.v1",motion_id,structure])):
            raise ValueError("Inconsistent record identifier")
        ids.add(e["row_id"])
        expected = structure["passes"] and m["settled"] and m["sampled_torque_passes"] is True
        if e["combined_pass"] is not expected or not math.isfinite(m["final_error_m"]) or m["final_error_m"]<0:
            raise ValueError("Inconsistent result")
        grouped[design,braking][name] = (expected,m["final_error_m"])
    options = []
    for design,(wall,delta,mass,_) in models.items():
        for braking in (False,True):
            cases = grouped[design,braking]
            if cases.keys()!=tasks.keys():
                raise ValueError("Incomplete development coverage")
            options.append(dict(design_sha256=design,wall_mm=wall,forearm_change_m=delta,braking=braking,
                forearm_mass_kg=mass,worst_final_error_m=max(v[1] for v in cases.values()),
                all_pass=all(v[0] for v in cases.values())))
    eligible = [o for o in options if o["all_pass"]]
    chosen = min(eligible,key=lambda o:(o["forearm_mass_kg"],o["worst_final_error_m"],o["design_sha256"],o["braking"]),default=None)
    baseline = next(o for o in options if o["wall_mm"]==4 and o["forearm_change_m"]==0 and o["braking"])
    return dict(schema="daedalus.development_selection.v1",status="selected" if chosen else "no_eligible_combination",
        rule="pass_every_task_then_min_mass_worst_error_design_sha256_braking",development_tasks=sorted(tasks),
        development_file_sha256=hashlib.sha256(raw).hexdigest(),manifest_sha256=ledger["manifest_sha256"],
        policy_sha256=policy["content_sha256"],thresholds=dict(MOTION,holding_limits_nm=[10.]*6,
            density_kg_m3=2700.,tip_load_n=100.,stress_limit_pa=1e6,deflection_limit_m=5e-6),
        evaluated_records=len(ids),eligible_combinations=len(eligible),candidate=chosen,baseline=baseline)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,nargs="?",default=ROOT/"embodiment-development-v1.jsonl")
    args = parser.parse_args()
    try:
        frozen = select(args.input)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(frozen,sort_keys=True,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
