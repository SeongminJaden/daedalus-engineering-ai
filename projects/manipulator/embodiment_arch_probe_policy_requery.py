"""One raw frozen-adapter diagnostic per corrected endpoint, with the original gate retained."""
import json
import math
import numpy as np
from scipy.spatial import ConvexHull
from . import embodiment_arch_probe_command_fidelity as fidelity
from . import embodiment_frozen_clone_adapter as clone

SOURCE = ("embodiment-arch-probe-command-fidelity-v1.json",
          "8e5d311fdc765d433fbb7310835c3175116c6494ca15f07ca2b52913009e43ad")


def study():
    fixed=fidelity.search.prior.frontier.prior.support.grid.fixed
    map_file=fidelity.search.prior.frontier.prior.SOURCE
    src=fixed.load(*SOURCE)
    support=fixed.load(*map_file)
    contract=clone.contract()
    train_file=(clone.bc.TRAIN,support["sources"][clone.bc.TRAIN])
    cp_file=(clone.bc.CHECKPOINT,clone.CHECKPOINT_FILE_SHA)
    train=fixed.load(*train_file)
    checkpoint=fixed.load(*cp_file)
    clone.bc.verify(train)
    if (src["sources"][map_file[0]]!=map_file[1] or src["task"]!=support["task"] or src["task"]["split"]!="held_out"
            or support["policy"]!=contract or src["policy_contract_sha256"]!=clone.bc._digest(contract)
            or checkpoint["train_sha256"]!=train["content_sha256"]
            or any(e["task"]["split"]!="train" or e["task"]["family"]==src["task"]["family"] for e in train["episodes"])):
        raise ValueError("Incompatible source, checkpoint or split")
    inputs=[np.subtract(s["goal_xyz"],s["tool_xyz"]) for e in train["episodes"] for s in e["samples"]]
    planes=ConvexHull(np.unique(inputs,axis=0)).equations
    rows=[]
    for r in src["rows"]:
        if r["forearm_change_m"]!=0:
            continue
        case,=(c for c in support["cases"] if c["pair_id"]==r["pair_id"] and c["height_mm"]==src["base_height_mm"])
        site,=(s for s in case["sites"] if s["target_sha256"]==r["target_sha256"])
        prior_target=fidelity.command(site,clone.bc._digest,src["policy_contract_sha256"])
        if (case["seed_sha256"]!=r["seed_sha256"] or clone.bc._digest(site["response"])!=r["response_sha256"]
                or prior_target.tolist()!=r["command_target_m"] or site["request"]["goal_xyz"]!=r["goal_m"]):
            raise ValueError("Prior call mismatch")
        state=r["states"]["nominal_opt"]
        loaded=np.add(state["rigid_tcp_m"],state["displacement_base_m"])
        goal=r["goal_m"]
        req=clone.make_request(loaded.tolist(),goal)
        cmd=clone.infer(req)
        e=math.dist(loaded,goal)
        if not math.isclose(e,state["goal_error_m"],abs_tol=1e-15,rel_tol=0):
            raise ValueError("Loaded observation differs")
        violation=float(max(planes[:,:3]@(goal-loaded)+planes[:,3]))
        inside=violation<=support["hull_tolerance_m"]
        rows.append(dict(pair_id=r["pair_id"],seed_sha256=r["seed_sha256"],design_sha256=r["design_sha256"],
            q_sha256=state["q_sha256"],target_sha256=r["target_sha256"],prior_request=site["request"],
            prior_response=site["response"],prior_response_sha256=r["response_sha256"],
            requery=req,raw_response=cmd,response_sha256=clone.bc._digest(cmd),hull_facet_violation_m=violation,
            domain_decision="permitted" if inside else "abstain",gated_response=cmd if inside else None,
            observation_goal_error_m=e,action_norm_m=math.hypot(*cmd["tool_delta_xyz_m"]),
            raw_command_goal_error_m=math.dist(cmd["command_target_xyz_m"],goal),
            raw_command_shift_m=math.dist(cmd["command_target_xyz_m"],prior_target)))
    return dict(schema="daedalus.arch_probe_policy_requery.v1",sources=dict([SOURCE,map_file,train_file,cp_file]),
                task=src["task"],contract=contract,base_height_mm=src["base_height_mm"],wall_mm=src["wall_mm"],
                wrench=src["wrench"],hull_tolerance_m=support["hull_tolerance_m"],rows=rows,
                scope="One diagnostic evaluation of the stateless frozen mapping per nominal-arm nominal-load "
                "optimized endpoint. Observation is rigid FK plus static beam displacement, goal unchanged. "
                "Raw out-of-domain outputs are extrapolations; the inherited gate abstains. No command "
                "execution, further IK, policy update, sensor measurement or timed interaction.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
