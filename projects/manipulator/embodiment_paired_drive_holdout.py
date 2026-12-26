"""Score fixed four-family drive choices jointly on two distinct archived inspection fixtures."""
from . import embodiment_locking_collar_transfer as collar
from . import embodiment_equivariant_wall_dataset as io

DEV = ("embodiment-drive-family-folds-v1.json",collar.FOLDS_SHA)
TEST = {
    "locking_collar":("embodiment-locking-collar-transfer-v1.json","2996ff237c02ea1c83774bb4e87fd50f8cf497d465cbef3b214c30af8d77f4f8"),
    "bayonet_socket":("embodiment-bayonet-socket-transfer-v1.json","57ed4bd0fc0fc5737c9eb2f5fa38c64ce052fa11315af3e09c286ec9392c16c1")}


def seal(dev):
    if set(dev["task_sha256"])!=set(collar.history.FAMILIES) or len(set(dev["task_sha256"].values()))!=4:
        raise ValueError("Unexpected development split")
    body=dict(sources=dict([DEV]),groups=dev["task_sha256"],identities=dev["candidates"],
              choices=collar.stable_choices(dev))
    return dict(body=body,sha256=collar.source.digest(body))


def prepare(receipt,source,seen_groups,seen_executions):
    body=receipt["body"]
    if collar.source.digest(body)!=receipt["sha256"]:
        raise ValueError("Development decision changed")
    task,protocol=source["task"],source["protocol"]
    group=task["task_sha256"]
    if (group in seen_groups or group in body["groups"].values() or group!=collar.source.digest(task["goals_m"])
        or protocol["goal_m"]!=task["goals_m"] or len(task["goals_m"])!=2 or protocol["deadlines_s"]!=[.5,1.]
        or (protocol["frame"],protocol["payload_kg"],protocol["control_hz"],protocol["plant_hz"])!=("base",.125,32,256)
        or any(source["prior_family_hashes"].get(k)!=v for k,v in body["groups"].items())):
        raise ValueError("Duplicate task or incompatible split/clock/load")
    for drive,case in task["cases"].items():
        if case["identity"]!=body["identities"][drive+"/adapted"] or set(case["modes"])!={"adapted"}:
            raise ValueError("Unmatched design, policy or release")
        state_hash=case["identity"]["start_sha256"]
        if (case["start_sha256"]!=state_hash or case["commissioning_traces"]!=case["identity"]["commissioning_traces"]
            or case["mass_kg"]!=case["identity"]["mass_kg"]):
            raise ValueError("Changed commissioning or drive mass")
        for leg,deadline in zip(case["modes"]["adapted"]["legs"],protocol["deadlines_s"],strict=True):
            if leg["deadline_s"]!=deadline or (collar.source.digest(leg["start"]) if leg["start"] else None)!=state_hash:
                raise ValueError("Broken achieved-state handoff")
            state_hash=None
            if leg["status"]=="passed":
                final=leg["outcome"]["run"]["trace"][-1]
                state_hash=collar.source.digest({k:final[k] for k in ("q_rad","qd_rad_s","reference_q_rad")})
    records,count=collar.focus.selection.summarize(task)
    ids={m["execution_key"] for r in records.values() for m in r["marks"] if m["execution_key"]}
    if ids & seen_executions or len(ids)!=count or count!=source["unique_executions"]:
        raise ValueError("Duplicate or inconsistent matched execution")
    return records,group,ids


def audit():
    def read(ref):
        return io.pinned(io.ROOT/ref[0],ref[1])
    decision=seal(read(DEV))
    groups,evidence={}, {}
    registered_limits=None
    ids=set()
    for family,pin in TEST.items():
        archive=read(pin)
        if registered_limits is None:
            registered_limits=archive["limits"]
        elif registered_limits!=archive["limits"]:
            raise ValueError("Different physical gates across fixtures")
        rec,group,new_ids=prepare(decision,archive,set(groups.values()),ids)
        evidence[family]=rec
        groups[family]=group
        ids.update(new_ids)
    scenarios={}
    identities=decision["body"]["identities"]
    for name,frozen in decision["body"]["choices"].items():
        budgets=frozen["budgets"]
        options={}
        for key in identities:
            per_task={family:collar.history.score(records.get(key),budgets,2) for family,records in evidence.items()}
            states={score["status"] for score in per_task.values()}
            status="ineligible" if "ineligible" in states else "unassessed" if "unassessed" in states else "eligible"
            options[key]=dict(status=status,families=per_task)
        observed=[k for k,r in options.items() if r["status"]=="eligible"]
        oracle=min(observed,key=lambda k:(identities[k]["mass_kg"],k),default=None)
        key=frozen["candidate"]
        status=options[key]["status"] if key else "abstained"
        regret=identities[key]["mass_kg"]-identities[oracle]["mass_kg"] if status=="eligible" and oracle else None
        scenarios[name]=dict(frozen_choice=key,status=status,candidates=options,observed_oracle=oracle,
                             observed_mass_regret_kg=regret,missed_observed_feasible=key is None and bool(observed))
    return dict(schema="daedalus.paired_drive_holdout.v1",seal=decision,sources=TEST,evaluation_groups=groups,
                limits=registered_limits,observed_executions=len(ids),episodes=evidence,scenarios=scenarios,
                scope="Retrospective two-family evaluation; four-family choice sealed without either target. "
                      "Shared commissioning per drive. Evaluation families were previously observed, and bayonet "
                      "was authored after the collar evaluation. Frozen-mode routes unavailable on these fixtures.")


if __name__=="__main__":
    print(io.prior.encoded(audit()),end="")
