"""Decide only among complete successful candidates in the pinned shelf episode receipt."""
import json
import hashlib
from itertools import combinations
from . import embodiment_shelf_paired_episode_export as receipt

SHA = "4cf6a4061b5f762ad0e5b0738c769d7eddd673371d2f1ab4687f5fbc9f2a071f"
ARCHIVE = receipt.ARCHIVE.with_name("embodiment-shelf-episode-decision-v1.json")
# The fixed holds score arrival tracking; moving phases must pass all physical gates.
PHYSICAL = {"unclipped","stock","displacement_m","stress_pa"}
REQUIRED = {
    "preparation":PHYSICAL|{"travel","deadline"},
    "preparation_hold":PHYSICAL|{"tracking","completed","terminal_joint","terminal_speed"},
    "first_move":PHYSICAL|{"completed"},
    "first_hold":PHYSICAL|{"completed","tracking"},
    "second_move":PHYSICAL|{"completed","tracking"},
}


def assess(episode):
    observed=[]
    phases=[]
    for stage in episode["stages"]:
        label=stage["labels"]
        name=stage["phase"]
        failed=[]
        missed=[]
        if label is None:
            status="blocked"
        else:
            observed.append(stage)
            failed=sorted(k for k in REQUIRED[name] if label["checks"].get(k) is not True)
            missed=sorted(k for k,v in label["checks"].items() if v is False and k not in REQUIRED[name])
            status="failed" if failed else "passed"
        phases.append(dict(phase=name,status=status,failed_gates=failed,deferred_check_misses=missed,
                           execution_sha256=stage["execution_sha256"]))
    completed=(len(observed)==len(REQUIRED) and all(s["labels"]["stop"] is None for s in observed))
    eligible=(episode["static_path_pass"] and episode["preparation_released"] and episode["sequence_pass"]
              and episode["sites_status"]==["passed","passed"] and all(p["status"]=="passed" for p in phases))
    labels=[s["labels"] for s in observed]
    metrics=dict(observed_through_s=max((s["deadline_tick"] for s in observed),default=0)/episode["protocol"]["control_hz"],
                 max_requested_nm=max((v["peak_requested_nm"] for v in labels),default=None),
                 max_stress_pa=max((v["peak_stress_pa"] for v in labels),default=None))
    return dict(episode_id=episode["episode_id"],design_sha256=episode["design_sha256"],protocol_sha256=episode["protocol_sha256"],
                selected_seed=episode["selected_seed"],forearm_mass_kg=episode["mass_kg"],sites_status=episode["sites_status"],
                phases=phases,eligible=eligible,observed_metrics=metrics,all_phases_observed=completed,
                successful_route_objectives=dict(mass_kg=episode["mass_kg"],elapsed_s=metrics["observed_through_s"],
                    peak_requested_nm=metrics["max_requested_nm"],peak_stress_pa=metrics["max_stress_pa"]) if eligible else None)


def decision(doc):
    receipt.validate(doc)
    candidates=[assess(e) for e in doc["episodes"]]
    feasible=[c for c in candidates if c["eligible"]]
    objectives=("mass_kg","elapsed_s","peak_requested_nm","peak_stress_pa")
    def order(c):
        return tuple(c["successful_route_objectives"][k] for k in objectives)
    front=[c for c in feasible if not any(all(x<=y for x,y in zip(order(d),order(c))) and order(d)!=order(c) for d in feasible)]
    pairs=[dict(episodes=[a["episode_id"],b["episode_id"]],same_design=a["design_sha256"]==b["design_sha256"],
                same_protocol=a["protocol_sha256"]==b["protocol_sha256"],
                same_selected_seed=a["selected_seed"]==b["selected_seed"],
                same_target_joint_posture=a["selected_q_rad"]==b["selected_q_rad"])
           for a,b in combinations(doc["episodes"],2)]
    return dict(schema="daedalus.shelf_episode_decision.v1",source_sha256=SHA,group_id=doc["group_id"],
                task=doc["task"],policy_sha256=doc["policy_sha256"],teacher_content_sha256=doc["teacher_content_sha256"],
                split=doc["split"],training_allowed=False,candidates=candidates,pairs=pairs,
                eligible_episode_ids=[c["episode_id"] for c in feasible],frontier_episode_ids=[c["episode_id"] for c in front],
                selected_episode_id=min(front,key=lambda c:(*order(c),c["episode_id"]))["episode_id"] if front else None)


def audit(path=receipt.ARCHIVE):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("Unrecognized episode receipt")
    return decision(json.loads(raw))


if __name__=="__main__":
    print(receipt.encode(audit()).decode())
