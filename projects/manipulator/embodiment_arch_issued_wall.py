"""Transfer archived primary joint commands across three matched forearm wall models.

Each model uses its own mass, inertia and beam rigidity. The archived held-out task
gate, original joint commands, start state and paired zero-load schedule are fixed.
Model-based feedback torques evolve with each matched plant. Retained abstentions
have no command and no simulated result. The output is synthetic tracking and
sampled beam demand, without a structural allowable or installed actuator claim.
"""
from concurrent.futures import ProcessPoolExecutor
import json
from core.assembly import forward_kinematics
from . import embodiment_arch_issued_payload as prior

PARENT=("embodiment-arch-issued-payload-v1.json",
        "9f3e9fde8b727046e697a45aacd574bf9c73e0cf4ff90aae6310f086e42eac93")
grid=prior.prior.lineage.support.grid
fixed=grid.fixed


def model(change,extension,gauge):
    stock=fixed.bc._changed_forearm_length(fixed.bc.build_arm(),change)
    stock.tool_offset_m+=extension
    return prior.prior.timing.section_arm(stock,(50,70,gauge))


def run(job):
    change,extension,gauge,row,mass=job
    return prior.loaded_run(model(change,extension,gauge),row,mass)


def study():
    parent=fixed.load(*PARENT)
    source=fixed.load(*prior.SOURCE)
    route_file=grid.base.stock.SOURCE
    route=fixed.load(*route_file)
    if (parent["sources"][prior.SOURCE[0]]!=prior.SOURCE[1] or parent["sources"][route_file[0]]!=route_file[1]
            or parent["contract_sha256"]!=source["contract_sha256"] or parent["task"]!=source["task"]):
        raise ValueError("Changed policy, task or archived reference lineage")
    extension=route["extension_local_x_m"]
    pairs=[]
    jobs=[]
    pending=[]
    for pair,ref in zip(parent["pairs"],source["pairs"],strict=True):
        change=pair["forearm_change_m"]
        stock=model(change,extension,4)
        if (fixed.bc._digest(stock.model_dump(mode="json"))!=pair["design_sha256"]
                or any(pair[k]!=ref[k] for k in ("seed_sha256","design_sha256","pair_id"))):
            raise ValueError("Control design or seed differs")
        models={k:model(change,extension,k) for k in (3,3.5,4)}
        rows=[]
        for old,row in zip(pair["rows"],ref["rows"],strict=True):
            record={k:v for k,v in old.items() if k!="scenarios"}
            rows.append(record)
            if any(row[k]!=old[k] for k in ("name","goal_m","target_sha256","gate","duration_s","response_sha256")):
                raise ValueError("Changed source action or target")
            if old["gate"]=="abstained":
                if old["scenarios"] is not None or row["trial"] is not None:
                    raise ValueError("Unexpected abstention execution")
                record["walls"]=None
                continue
            trial=row["trial"]
            if (fixed.bc._digest(trial)!=old["trial_sha256"]
                    or fixed.bc._digest(trial["rows"][0]["retained_q_rad"])!=pair["seed_sha256"]
                    or old["command_target_m"]!=row["command_target_m"]):
                raise ValueError("Changed frozen command")
            record["walls"]={}
            for gauge,arm in models.items():
                for knot in trial["rows"]:
                    q=knot["retained_q_rad"]
                    if forward_kinematics(arm,q).tool_position().tolist()!=forward_kinematics(stock,q).tool_position().tolist():
                        raise ValueError("Section changed the archived FK")
                if gauge==4:
                    scenarios=old["scenarios"]
                else:
                    scenarios=[]
                    for m in prior.MASSES:
                        s=dict(payload_kg=m,execution=None)
                        scenarios.append(s)
                        if row["duration_s"] is not None:
                            jobs.append((change,extension,gauge,row,m))
                            pending.append(s)
                record["walls"][str(gauge)]=dict(design_sha256=fixed.bc._digest(arm.model_dump(mode="json")),
                    section=prior.dyn.structure.section(arm),scenarios=scenarios)
        pairs.append(dict(**{k:pair[k] for k in ("pair_id","forearm_change_m","seed_sha256","design_sha256")},rows=rows))
    with ProcessPoolExecutor(max_workers=3) as pool:
        for target,execution in zip(pending,pool.map(run,jobs),strict=True):
            target["execution"]=execution
    return dict(schema="daedalus.arch_issued_wall.v1",sources={PARENT[0]:PARENT[1],**parent["sources"]},
                task=parent["task"],protocol=parent["protocol"],checkpoint_file_sha256=parent["checkpoint_file_sha256"],
                contract_sha256=parent["contract_sha256"],scope=__doc__,pairs=pairs)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
