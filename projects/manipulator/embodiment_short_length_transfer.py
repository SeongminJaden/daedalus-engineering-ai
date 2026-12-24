"""Apply the frozen short-arm policy to explicit forearm-length endpoints at the new start."""
import argparse
import json

from core.assembly import forward_kinematics
from . import embodiment_design_support_factorial as factorial

source, transfer = factorial.source, factorial.transfer
FACTORIAL_SHA = "4281f791d414754237a99bfb3d37f503cd13405073aed3f6e8b983c5537afed9"
OFFSETS_M = (-.0005, 0., .0005)


def candidate(short_arm, offset):
    if offset not in OFFSETS_M:
        raise ValueError("Unregistered length offset")
    return source.panel.prior._changed_forearm_length(short_arm,offset)


def study(fit_path, factorial_path, transfer_path):
    fit=factorial.load(fit_path,factorial.HASHES[0])
    controls=factorial.load(factorial_path,FACTORIAL_SHA)
    original=factorial.load(transfer_path,factorial.HASHES[2])
    if controls["source_hashes"] != list(factorial.HASHES) or original["source_sha256"]!=factorial.HASHES[0]:
        raise ValueError("Mismatched parent lineage")
    short=source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(),-.02)
    nominal_sha=source.digest(short.model_dump(mode="json"))
    record=next(r for r in fit["rows"] if r["design"]=="short")
    model=record["model"]
    if model["design_sha256"]!=nominal_sha or source.digest(model)!=record["model_sha256"]:
        raise ValueError("Unexpected policy training design or model")
    seed=controls["seeds_rad"][1]
    if seed!=list(transfer.SEED):
        raise ValueError("Changed start")
    sites=controls["goal_sets_m"][1]
    by_goal={tuple(r["goal_m"]):r for r in original["rows"] if r["design"]=="short"}
    rows=[]
    for offset in OFFSETS_M:
        arm=candidate(short,offset)
        design_sha=source.digest(arm.model_dump(mode="json"))
        tool=forward_kinematics(arm,seed).tool_position().tolist()
        cases=[]
        for i,goal in enumerate(sites):
            req=source.gate.adapter.make_request(tool,goal)
            # Identify the model by its training design. The separately hashed execution
            # design supplies the observation, deterministic IK, controller, plant and beam.
            gate=source.issue(model,req,nominal_sha)
            control=by_goal[tuple(goal)]
            fact=next(r for r in controls["rows"] if r["design"]=="short" and
                      (r["seed_index"],r["goal_set"],r["site"])==(1,1,i))
            if fact["run_sha256"]!=source.digest(control["adapted"]["dynamic"]):
                raise ValueError("Factorial and original control differ")
            if offset==0:
                if req!=control["request"] or gate!=control["adapted_gate"] or design_sha!=nominal_sha:
                    raise ValueError("Nominal observation, model or geometry parity failed")
                assessment=control["adapted"]
            else:
                assessment=transfer.execution(arm,goal,gate["command_m"])
            cases.append(dict(index=i,goal_m=goal,request=req,gate=gate,assessment=assessment,
                              reused_control=offset==0,nominal_control_sha256=fact["run_sha256"]))
        rows.append(dict(offset_m=offset,execution_design_sha256=design_sha,section=source.static.beam.section(arm),
                         passed_both=all(c["assessment"]["status"]=="pass" for c in cases),cases=cases))
    return dict(schema="daedalus.short_length_transfer.v1", fit_sha256=factorial.HASHES[0],
                factorial_sha256=FACTORIAL_SHA,transfer_sha256=factorial.HASHES[2],model_sha256=record["model_sha256"],
                policy_training_design_sha256=nominal_sha,seed_q_rad=seed,protocol=controls["protocol"],
                duration_s=.5,all_sampled_lengths_pass=all(r["passed_both"] for r in rows),rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fit")
    parser.add_argument("factorial")
    parser.add_argument("transfer")
    args=parser.parse_args()
    print(json.dumps(study(args.fit,args.factorial,args.transfer),sort_keys=True,indent=2,allow_nan=False))
