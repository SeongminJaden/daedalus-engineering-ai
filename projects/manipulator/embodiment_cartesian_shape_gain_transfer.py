"""Development-only gain selection followed by frozen shelf transfer at 800 Hz."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_cartesian_shelf_shape_pareto as shape

wall = shape.wall
base = wall.base
PANEL = wall.structure.slowing.shelf.PANEL_SOURCE
SHELF = ("embodiment-cartesian-shelf-shape-pareto-v1.json",
         "eb52c6141285e9e35e208f1e8287dbc285aba5436ad4449f931e61f860389c07")
GRID = ((36,12),(36,15),(45,12),(45,15))
SHAPES = ((50,70,2),(40,80,2))
POLICIES = ("teacher","clone")
OBJECTIVE = ["minimize incomplete runs","maximize policies passing both post-start deadlines",
             "minimize worst post-start error across both policies","earliest declared grid index"]


def evaluate(job):
    dims,gains,route,policy,dt,reference_sha = job
    bc = base.retime.policy.learned.bc
    ref = bc._changed_forearm_length(bc.build_arm(),.02)
    arm = wall.section_arm(ref,dims)
    trial = route["policies"][policy]
    if (route["forearm_delta_m"]!=.02 or bc._digest(ref.model_dump(mode="json"))!=route["design_sha256"] or
        bc._digest(trial)!=reference_sha):
        raise ValueError("Changed arm or policy path")
    # Workers run one job at a time; restore module constants before reusing the process.
    old = base.fb.KP,base.fb.KD
    try:
        base.fb.KP,base.fb.KD = gains
        run = base.replay(arm,trial,dt,800,hold_acceleration=wall.structure.slowing.shelf.position.position_acceleration)
    finally:
        base.fb.KP,base.fb.KD = old
    return dict(shape="x".join(map(str,dims)),kp=gains[0],kd=gains[1],split=route["split"],task_id=route["task_id"],
                record_id=route["record_id"],policy=policy,reference_sha256=reference_sha,segment_s=dt,
                design_sha256=bc._digest(arm.model_dump(mode="json")),feedback_sha256=bc._digest(run),run=run)


def choose(rows, design):
    if (len(rows)!=8 or any(r["split"]!="development" or r["shape"]!=design or
            r["task_id"]!=PANEL_ID for r in rows) or
        {(r["kp"],r["kd"],r["policy"]) for r in rows}!={(p,d,n) for p,d in GRID for n in POLICIES}):
        raise ValueError("Expected complete development-only candidate roster")
    if len({(r["record_id"],r["design_sha256"]) for r in rows})!=1 or any(
        len({(r["reference_sha256"], r["segment_s"]) for r in rows if r["policy"]==n})!=1 for n in POLICIES):
        raise ValueError("Unpaired candidate references")
    scores=[]
    for i,(p,d) in enumerate(GRID):
        trials=[r["run"] for r in rows if (r["kp"],r["kd"])==(p,d)]
        failures=sum(bool(run["failure"]) or any(s["error_m"] is None for s in run["sites"]) for run in trials)
        errors=[s["error_m"] for run in trials for s in run["sites"][1:] if s["error_m"] is not None]
        scores.append(dict(kp=p,kd=d,incomplete=failures,passing=sum(run["passes_all"] for run in trials),
                           worst_error_m=max(errors,default=None),grid_index=i))
    best=min(scores,key=lambda r:(r["incomplete"],-r["passing"],r["worst_error_m"] if r["worst_error_m"] is not None else float("inf"),r["grid_index"]))
    return dict(scores=scores,selected=[best["kp"],best["kd"]],development_rows_sha256=wall.digest(rows))


PANEL_ID = "17980f70cadc707a61c22ee9a74aeb4971dd349a0a544c87546e78d99fdb9e34"


def study():
    load=base.retime.policy.segments.load
    panel=load(*PANEL)
    routes=load(*base.retime.SOURCE)
    if panel["route_sha256"]!=base.retime.SOURCE[1] or panel["split"]!="development":
        raise ValueError("Panel lineage mismatch")
    development,=(r for r in routes["records"] if r["task_id"]==PANEL_ID and r["forearm_delta_m"]==.02 and r["split"]=="development")
    pc={c["policy"]:c for c in panel["cases"] if c["record_id"]==development["record_id"]}
    jobs=[(s,g,development,n,pc[n]["segment_s"],pc[n]["reference_sha256"]) for s in SHAPES for g in GRID for n in POLICIES]
    with ProcessPoolExecutor(max_workers=4) as pool:
        dev=list(pool.map(evaluate,jobs))
        choices={name:choose([r for r in dev if r["shape"]==name],name) for name in sorted({r["shape"] for r in dev})}
        lock=dict(grid=GRID,objective=OBJECTIVE,panel_source_sha256=PANEL[1],choices=choices)
        decision_sha=wall.digest(lock)
        # The only selection call has completed. Now score the held-out baseline and locked candidates.
        shelf=load(*SHELF)
        transfer,=(r for r in routes["records"] if r["task_id"]==shelf["task_id"] and r["forearm_delta_m"]==.02 and r["split"]=="held_out")
        sc={(c["shape_id"],c["policy"]):c for c in shelf["cells"]}
        jobs=[]
        for s in SHAPES:
            name="x".join(map(str,s))
            for g in dict.fromkeys((GRID[0],tuple(choices[name]["selected"]))):
                for n in POLICIES:
                    c=sc[name,n]
                    jobs.append((s,g,transfer,n,c["segment_s"],c["reference_sha256"]))
        held=list(pool.map(evaluate,jobs))
    for r in held:
        c=sc[r["shape"],r["policy"]]
        if r["design_sha256"]!=c["design_sha256"]:
            raise ValueError("Shelf design changed")
        if (r["kp"],r["kd"])==GRID[0]:
            baseline,=(x for x in c["runs"] if x["plant_hz"]==800)
            if baseline["feedback_sha256"]!=r["feedback_sha256"]:
                raise ValueError("Shelf baseline feedback mismatch")
    return dict(schema="daedalus.cartesian_shape_gain_transfer.v1",sources=dict((PANEL,SHELF,base.retime.SOURCE)),
                checkpoint_sha256=routes["checkpoint_sha256"],teacher_sha256=routes["teacher_sha256"],
                control_hz=40,plant_hz=800,phase=0,payload_kg=0.,development=dev,decision=lock,decision_sha256=decision_sha,
                held_out=held,scope="One synthetic development panel and one previously studied held-out shelf. "
                "Matched controller/plant geometry, frozen position-targeted feedforward and policy-specific 2x duration. "
                "Only gains adapted. Discrete grid; no generalization, structural or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
