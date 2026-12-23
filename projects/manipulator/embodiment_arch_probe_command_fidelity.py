"""Separate loaded endpoint error relative to the frozen command and the task goal."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_probe_minimax as search
from . import embodiment_arch_probe_minimax_pareto as pareto

HEIGHT_MM = 171.5625
WALL_MM = 3


def command(site, digest, contract_sha):
    request, response = site["request"], site["response"]
    if (site["status"]!="evaluated" or request["contract_sha256"]!=contract_sha or
            response["contract_sha256"]!=contract_sha or request["request_sha256"]!=response["request_sha256"] or
            digest({k:v for k,v in request.items() if k!="request_sha256"})!=request["request_sha256"] or
            site["goal_m"]!=request["goal_xyz"]):
        raise ValueError("Unpaired policy request, response or goal")
    target=np.asarray(request["tool_xyz"])+response["tool_delta_xyz_m"]
    if target.tolist()!=response["command_target_xyz_m"]:
        raise ValueError("Frozen command target differs from observed TCP plus action")
    return target


def study():
    fixed=search.prior.frontier.prior.support.grid.fixed
    minimized=fixed.load(*pareto.SOURCE)
    nominal=fixed.load(*search.sensitivity.SOURCE)
    map_file=search.prior.frontier.prior.SOURCE
    mapped=fixed.load(*map_file)
    route_file=search.prior.frontier.prior.support.grid.base.stock.SOURCE
    route=fixed.load(*route_file)
    contract_sha=fixed.bc._digest(mapped["policy"])
    if (minimized["sources"][search.sensitivity.SOURCE[0]]!=search.sensitivity.SOURCE[1] or
            any(a["policy_contract_sha256"]!=contract_sha or a["task"]!=mapped["task"] for a in (minimized,nominal))
            or mapped["sources"][route_file[0]]!=route_file[1]):
        raise ValueError("Study lineage mismatch")
    rows=[]
    for r in minimized["rows"]:
        if r["height_mm"]!=HEIGHT_MM:
            continue
        c,=(v for v in r["designs"] if v["wall_mm"]==WALL_MM)
        src,=(a for a in mapped["cases"] if a["design_sha256"]==r["design_sha256"] and a["pair_id"]==r["pair_id"])
        s,=(v for v in src["sites"] if v["target_sha256"]==r["target_sha256"])
        target=command(s,fixed.bc._digest,contract_sha)
        if fixed.bc._digest(s["response"])!=r["response_sha256"] or src["seed_sha256"]!=r["seed_sha256"]:
            raise ValueError("Source command or seed differs")
        match,=(a for a in nominal["rows"] if a["design_sha256"]==r["design_sha256"] and a["target_sha256"]==r["target_sha256"])
        opt,=(a["states"]["clone"] for a in match["designs"] if a["design_sha256"]==c["design_sha256"])
        arm=fixed.bc._changed_forearm_length(fixed.bc.build_arm(),r["forearm_change_m"])
        arm.tool_offset_m+=route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m=HEIGHT_MM/1000
        variant=search.prior.beam.registered.prior.wall.section_arm(arm,(50,70,WALL_MM))
        if fixed.bc._digest(variant.model_dump(mode="json"))!=c["design_sha256"]:
            raise ValueError("Selected gauge geometry mismatch")
        coeff=search.prior.beam.coefficients(variant.link("forearm"))
        minimax=c["states"]["clone"]
        goal=np.array(r["goal_m"])
        states={}
        for label,q,baseline in (("original",s["increment"]["q_after_rad"],opt["initial"]["objective_m"]),
                                 ("nominal_opt",opt["final"]["q_rad"],opt["final"]["objective_m"]),
                                 ("minimax",minimax["final_q_rad"],minimax["final"]["errors_m"][2])):
            pose=forward_kinematics(variant,q)
            displacement=search.prior.beam.demand(variant,pose,nominal["wrench"],coeff)["tcp_displacement_base_m"]
            goal_residual=(pose.tool_position()-goal)+displacement
            command_residual=(pose.tool_position()-target)+displacement
            goal_error=float(np.linalg.norm(goal_residual))
            if not math.isclose(goal_error,baseline,abs_tol=1e-18,rel_tol=0):
                raise ValueError("Prior loaded objective mismatch")
            states[label]=dict(q_sha256=fixed.bc._digest(q),rigid_tcp_m=pose.tool_position().tolist(),
                               displacement_base_m=displacement,loaded_minus_command_m=command_residual.tolist(),
                               loaded_minus_goal_m=goal_residual.tolist(),goal_error_m=goal_error,
                               command_error_m=float(np.linalg.norm(command_residual)))
        rows.append(dict(pair_id=r["pair_id"],seed_sha256=r["seed_sha256"],goal_m=r["goal_m"],
                         target_sha256=r["target_sha256"],forearm_change_m=r["forearm_change_m"],
                         design_sha256=c["design_sha256"],response_sha256=r["response_sha256"],
                         request_sha256=s["request"]["request_sha256"],command_target_m=target.tolist(),
                         command_minus_goal_m=(target-goal).tolist(),states=states))
    return dict(schema="daedalus.arch_probe_command_fidelity.v1",
                sources=dict([pareto.SOURCE,search.sensitivity.SOURCE,map_file,route_file]),task=mapped["task"],
                policy_contract_sha256=contract_sha,base_height_mm=HEIGHT_MM,wall_mm=WALL_MM,wrench=nominal["wrench"],
                rows=rows,scope="The archived clone command is arm-specific because each policy observation uses its "
                "arm's FK. The goal is shared. Archived 4 mm rigid kinematic policy endpoint is conditioned on "
                "the 3 mm section for static loading; previous task-error postprocessing did not optimize "
                "command fidelity. One load magnitude, fixed endpoints, no training, inference or motion.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
