"""Freeze a two-family development gain choice before evaluating an original synthetic arch."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json

import numpy as np
from . import embodiment_cartesian_shape_gain_transfer as single
from . import embodiment_cartesian_path_transfer as paths

base = single.base
policy = base.retime.policy
bc = policy.learned.bc
digest = bc._digest
PANEL_RUNS = ("embodiment-cartesian-shape-gain-transfer-v1.json",
              "1c0a6b5bc1ced31e7d556f6e2a24c821462698e35f82ba25ffcabb3318da5b2f")
TEACHER = (bc.TEACHER,"7ac513461dff3a517b90a5e7df5cb0e864dd3f0120da57359f74da84b19dbf23")
CHECKPOINT = (bc.CHECKPOINT,"713d6737b22be002b5be3faa1cdd6d7592b7a3b17f5fc038917d16603b9e9c1e")
GENERATOR_SHA = "e3052bcbe151efd088bcd2b52d46c12a436b6806a3e184154d00162c6849da35"
FAMILIES = {"development":"diagonal_sweep","held_out":"arch"}


def protocol():
    return dict(version=1, development=["panel_zigzag","diagonal_sweep"],held_out=["arch"],
                origins_mm=bc.ORIGINS, generator_sha256=GENERATOR_SHA, geometry_delta_m=.02,
                ik=paths.PROTOCOL,reference="Sequential one-call teacher or clone; retained first solved knot at rest; retain failed knots.",
                retiming="21 samples per 4mm segment. Shared per-route duration = 2x finite sampled torque-bound minimum; skip missing/unbounded routes.",
                grid=single.GRID,shapes_mm=single.SHAPES,plant_hz=800,control_hz=40,
                tracking="Position-targeted hold acceleration; all post-start knots scored at 1 mm; zero phase and no reset.",
                objective=["fewest incomplete task/policy trials","most full-path passes, averaging fractions equally by family",
                           "least worst post-start error across tasks and policies","earliest grid index"])


def make_reference(task, teacher, checkpoint):
    split=task["split"]
    if task["family"]!=FAMILIES[split] or task["task_id"]!=digest([task["family"],task["xyz_m"]]):
        raise ValueError("Invalid original synthetic task")
    arm=bc._changed_forearm_length(bc.build_arm(),.02)
    route=dict(task=task["family"],split=split,task_id=task["task_id"],forearm_delta_m=.02,
               target_base_m=task["xyz_m"],design_sha256=digest(arm.model_dump(mode="json")))
    route["record_id"]=digest([route,paths.PROTOCOL])
    policies={}
    retiming={}
    for n,matrix in (("teacher",np.eye(3)*teacher["gain"]),("clone",np.asarray(checkpoint["weights"]))):
        rows=policy.replay(arm,route,matrix,paths.PROTOCOL)
        trial=dict(rows=rows,passed_sites=sum(r["passes"] for r in rows),all_pass=all(r["passes"] for r in rows))
        policies[n]=trial
        retiming[n]=base.retime.assess(arm,trial,paths.PROTOCOL)
    route.update(policies=policies,retiming=retiming)
    return route


def candidate(job):
    dims,gains,route,name=job
    bound=route["retiming"][name]
    minimum=bound["minimum_common_segment_s"]
    ref=digest(route["policies"][name])
    if bound["status"]=="bounded" and minimum:
        row=single.evaluate((dims,gains,route,name,2*minimum,ref))
    else:
        arm=single.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),.02),dims)
        row=dict(shape="x".join(map(str,dims)),kp=gains[0],kd=gains[1],policy=name,split=route["split"],
                 task_id=route["task_id"],record_id=route["record_id"],reference_sha256=ref,
                 design_sha256=digest(arm.model_dump(mode="json")),segment_s=None,feedback_sha256=None,run=None)
    return dict(**row,family=route["task"],retiming_status=bound["status"])


def choose(rows, shape, panel_task_id, development_ids):
    ids={"panel_zigzag":{panel_task_id},"diagonal_sweep":set(development_ids)}
    if len(ids["diagonal_sweep"])!=2 or ids["panel_zigzag"] & ids["diagonal_sweep"]:
        raise ValueError("Expected three distinct development tasks")
    expected={(f,t,n,p,d) for f,tasks in ids.items() for t in tasks for n in single.POLICIES for p,d in single.GRID}
    if (len(rows)!=len(expected) or any(r["split"]!="development" or r["shape"]!=shape for r in rows)
        or {(r["family"],r["task_id"],r["policy"],r["kp"],r["kd"]) for r in rows}!=expected):
        raise ValueError("Incomplete or contaminated development roster")
    if len({r["design_sha256"] for r in rows})!=1 or any(
        len({(r["record_id"],r["reference_sha256"],r["segment_s"]) for r in rows if r["task_id"]==t and r["policy"]==n})!=1
        for tasks in ids.values() for t in tasks for n in single.POLICIES):
        raise ValueError("Changed paired design, timing or reference")
    scores=[]
    for i,g in enumerate(single.GRID):
        group=[r for r in rows if (r["kp"],r["kd"])==g]
        counts={f:sum(bool(r["run"] and r["run"]["passes_all"]) for r in group if r["family"]==f) for f in ids}
        frac=sum(Fraction(counts[f],len(ids[f])*2) for f in ids)/len(ids)
        incomplete=sum(r["run"] is None or r["run"]["failure"] is not None for r in group)
        errors=[s["error_m"] for r in group if r["run"] for s in r["run"]["sites"][1:] if s["error_m"] is not None]
        scores.append(dict(kp=g[0],kd=g[1],incomplete=incomplete,passes=counts,family_mean_pass=float(frac),
                           worst_error_m=max(errors,default=None),grid_index=i))
    best=min(scores,key=lambda s:(s["incomplete"],-s["family_mean_pass"],s["worst_error_m"] if s["worst_error_m"] is not None else float("inf"),s["grid_index"]))
    return dict(selected=[best["kp"],best["kd"]],scores=scores,development_sha256=digest(rows))


def study():
    load=base.retime.policy.segments.load
    if sha256(Path(bc.__file__).read_bytes()).hexdigest()!=GENERATOR_SHA:
        raise ValueError("Changed original task generator")
    plan=protocol()
    teacher,checkpoint=load(*TEACHER),load(*CHECKPOINT)
    for artifact in (teacher,checkpoint):
        bc.verify(artifact)
    if teacher["content_sha256"]!=bc.TEACHER_HASH or checkpoint["content_sha256"]!=bc.CHECKPOINT_SHA:
        raise ValueError("Changed frozen policy")
    panel=load(*PANEL_RUNS)["development"]
    if any(r["split"]!="development" or r["task_id"]!=single.PANEL_ID for r in panel):
        raise ValueError("Unexpected panel source")
    dev=[dict(**r,family="panel_zigzag",retiming_status="bounded") for r in panel]
    tasks=list(bc.tasks("development"))
    refs=[make_reference(t,teacher,checkpoint) for t in tasks]
    ids=[t["task_id"] for t in tasks]
    with ProcessPoolExecutor(max_workers=4) as pool:
        dev.extend(pool.map(candidate,[(s,g,r,n) for s in single.SHAPES for g in single.GRID for r in refs for n in single.POLICIES]))
        locks={s:choose([r for r in dev if r["shape"]==s],s,single.PANEL_ID,ids) for s in sorted({r["shape"] for r in dev})}
        lock=dict(protocol_sha256=digest(plan),choices=locks,training_changed=False)
        lock_sha=digest(lock)
        # No arch reference construction, solve, score or retime before this point.
        held_tasks=list(bc.tasks("held_out"))
        if {t["task_id"] for t in held_tasks} & {*ids,single.PANEL_ID}:
            raise ValueError("Overlapping development and held-out IDs")
        arch=[make_reference(t,teacher,checkpoint) for t in held_tasks]
        jobs=[]
        for dims in single.SHAPES:
            name="x".join(map(str,dims))
            for g in dict.fromkeys((single.GRID[0],tuple(locks[name]["selected"]))):
                jobs.extend((dims,g,r,n) for r in arch for n in single.POLICIES)
        held=list(pool.map(candidate,jobs))
    return dict(schema="daedalus.cartesian_family_gain.v1",protocol=plan,
                sources=dict((PANEL_RUNS,single.PANEL,TEACHER,CHECKPOINT)),teacher_sha256=bc.TEACHER_HASH,
                checkpoint_sha256=bc.CHECKPOINT_SHA,development_references=refs,development=dev,decision=lock,
                decision_sha256=lock_sha,held_out_references=arch,held_out=held,
                scope="Fresh simulations from original Apache-2.0 task-generator source. No demonstration samples, fitting or external assets. "
                      "Two development families and one previously registered arch family; two translated arch origins are one family. "
                      "First long-arm reference build under this protocol, not a previously unseen family. No hardware claim.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
