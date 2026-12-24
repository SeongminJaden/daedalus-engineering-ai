"""Cross two saved joint starts with two authored goal sets using locked per-design adapters."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_design_support_new_start as transfer
from . import embodiment_short_duration_refinement as refinement

duration, source = transfer.duration, transfer.source
HASHES = (duration.parent.SOURCE_SHA, refinement.SOURCE_SHA,
          "ed50227ecd664babb50134827ae7b5eeaf92bb7b744eec66404bbc11823099e6")


def load(path, expected):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Unexpected factorial source")
    return json.loads(raw)


def crossed(arm, design_sha, model, seed, goal, request):
    delta = np.subtract(request["goal_xyz"],request["tool_xyz"])
    if any(np.array_equal(delta,x) for x in model["support"]):
        raise ValueError("Test displacement equals a fitting input")
    gate = source.issue(model,request,design_sha)
    command = gate["command_m"]
    if command is None:
        return gate, None, None, "abstained"
    ik = source.panel.prior.retarget(arm,seed,command,goal)
    if ik["status"]!="converged" or not ik["within_limits"]:
        return gate, ik, None, "ik_unavailable"
    rigid = duration.replay(arm,seed,ik["q_rad"],goal,16)
    beam = duration.parent.beam.evaluate(arm,rigid,source.CAPS["peak_root_stress_pa"],source.CAPS["peak_tip_displacement_m"])
    return gate, ik, dict(rigid=rigid,beam=beam), beam["status"]


def interaction(values):
    if any(v is None for v in values):
        return None
    oo,on,no,nn = values
    return (nn-on)-(no-oo)


def study(fit_path,original_path,new_path):
    fit, original, new = [load(p,h) for p,h in zip((fit_path,original_path,new_path),HASHES,strict=True)]
    if new["source_sha256"]!=HASHES[0] or new["baseline_contract"]!=fit["baseline_contract"]:
        raise ValueError("Policy source mismatch")
    seeds = [fit["seed_q_rad"],new["task"]["seed_q_rad"]]
    goals = [original["required_goals_m"],new["task"]["goals_m"][:2]]
    index_o = {(r["design"],tuple(r["goal_m"])):r for r in original["rows"] if r["method"]=="adapted"}
    index_n = {(r["design"],tuple(r["goal_m"])):r for r in new["rows"]}
    changes = dict(source.static.source.stations.DESIGNS)
    rows, summaries = [], []
    for design in fit["rows"]:
        name,model = design["design"],design["model"]
        arm=source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(),changes[name])
        ds=source.digest(arm.model_dump(mode="json"))
        ms=source.digest(model)
        if model["design_sha256"]!=ds or ms!=design["model_sha256"]:
            raise ValueError("Design or fitted model mismatch")
        cells=[]
        for i,seed in enumerate(seeds):
            tool=forward_kinematics(arm,seed).tool_position().tolist()
            for j,sites in enumerate(goals):
                cell=[]
                for site,goal in enumerate(sites):
                    req=source.gate.adapter.make_request(tool,goal)
                    status=run=gate=ik=None
                    if i==j:
                        src=(index_n if i else index_o)[name,tuple(goal)]
                        if (src["design_sha256"]!=ds or src["model_sha256"]!=ms or
                            (src["request"]["request_sha256"] if i else src["request_sha256"])!=req["request_sha256"]):
                            raise ValueError("Diagonal does not match design, goal, model or seed")
                        status=src["adapted"]["status"] if i else src["status_500ms"]
                        run=src["adapted"]["dynamic"] if i else src["achieved_500ms"]
                        gate=src["adapted_gate"] if i else design["tests"][site]["adapted_gate"]
                    else:
                        gate,ik,run,status=crossed(arm,ds,model,seed,goal,req)
                    beam=run["beam"] if run else None
                    entry=dict(design=name,design_sha256=ds,model_sha256=ms,seed_index=i,goal_set=j,site=site,
                        goal_m=goal,request=req,gate=gate,source_sha256=HASHES[i+1] if i==j else None,
                        status=status,terminal_error_m=beam["terminal_error_m"] if beam else None,
                        checks=beam["checks"] if beam else None,run_sha256=source.digest(run) if run else None,
                        new_ik=ik,new_run=run if i!=j else None)
                    cell.append(entry)
                    rows.append(entry)
                cells.append(cell)
        counts=[sum(r["gate"]["command_m"] is not None for r in cell) for cell in cells]
        passes=[sum(r["status"]=="pass" for r in cell) for cell in cells]
        summaries.append(dict(design=name,issued_counts=counts,pass_counts=passes,
            both_goals_pass=[p==2 for p in passes],coverage_count_interaction=interaction(counts),
            pass_count_interaction=interaction(passes),error_interaction_m=[
                interaction([cell[k]["terminal_error_m"] for cell in cells]) for k in range(2)]))
    return dict(schema="daedalus.design_support_factorial.v1",source_hashes=HASHES,seeds_rad=seeds,
        goal_sets_m=goals,cell_order=["original/original","original/new","new/original","new/new"],
        protocol=original["protocol"],duration_s=.5,method="frozen design-specific adapted policy",rows=rows,summaries=summaries)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fit")
    parser.add_argument("original")
    parser.add_argument("new")
    args=parser.parse_args()
    print(json.dumps(study(args.fit,args.original,args.new),sort_keys=True,indent=2,allow_nan=False))
