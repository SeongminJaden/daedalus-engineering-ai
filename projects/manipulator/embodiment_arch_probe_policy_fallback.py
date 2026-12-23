"""Dispatch held-out endpoint requests using archived support decisions and direct IK fallback."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_probe_policy_requery as prior

SOURCE = ("embodiment-arch-probe-policy-requery-v1.json",
          "b83b5cf13ae16e5d990ff9004e8dd3d03740832735b86d723ce62763716b1bfe")
IK_SOURCE = ("embodiment-arch-interior-point-ik-v1.json",
             "c00ce59b49a5a9defd41fe42c1a9797e35dd6af50b64b9e38c024a19a413e096")


def select(record,tolerance):
    distance=record["hull_facet_violation_m"]
    if not math.isfinite(distance) or not math.isfinite(tolerance) or tolerance<0:
        raise ValueError("Invalid gate evidence")
    permitted=distance<=tolerance
    response=record["gated_response"]
    if (record["domain_decision"] != ("permitted" if permitted else "abstain")
            or permitted != (response is not None)):
        raise ValueError("Gate contradicts recorded response")
    if permitted:
        if response["request_sha256"]!=record["requery"]["request_sha256"]:
            raise ValueError("Mismatched in-domain policy response")
        return "frozen_policy",response["command_target_xyz_m"]
    return "direct_ik",record["requery"]["goal_xyz"]


def study():
    search=prior.fidelity.search
    fixed=search.prior.frontier.prior.support.grid.fixed
    source=fixed.load(*SOURCE)
    fidelity=fixed.load(*prior.SOURCE)
    nominal=fixed.load(*search.sensitivity.SOURCE)
    route_file=search.prior.frontier.prior.support.grid.base.stock.SOURCE
    route=fixed.load(*route_file)
    ik=fixed.load(*IK_SOURCE)
    if (source["sources"][prior.SOURCE[0]]!=prior.SOURCE[1] or fidelity["sources"][search.sensitivity.SOURCE[0]]!=search.sensitivity.SOURCE[1]
            or source["task"]!=ik["parent_task"] or source["task"]!=nominal["task"]
            or source["contract"]!=prior.clone.contract() or nominal["policy_contract_sha256"]!=fixed.bc._digest(source["contract"])
            or source["wrench"]!=nominal["wrench"]):
        raise ValueError("Incompatible task, load or checkpoint")
    settings,=(r["ik"] for r in ik["rows"] if r["case"]=="registered_site" and r["forearm_change_m"]==0)
    result=[]
    for r in source["rows"]:
        mode,goal=select(r,source["hull_tolerance_m"])
        if mode!="direct_ik":
            raise ValueError("Pinned endpoints require the archived abstention")
        n,=(v for v in nominal["rows"] if v["pair_id"]==r["pair_id"] and v["target_sha256"]==r["target_sha256"]
            and v["height_mm"]==source["base_height_mm"] and v["seed_sha256"]==r["seed_sha256"])
        optimum,=(v["states"]["clone"]["final"] for v in n["designs"] if v["design_sha256"]==r["design_sha256"])
        q=optimum["q_rad"]
        if fixed.bc._digest(q)!=r["q_sha256"] or n["goal_m"]!=goal or n["response_sha256"]!=r["prior_response_sha256"]:
            raise ValueError("Unpaired seed, goal or original response")
        arm=fixed.bc._changed_forearm_length(fixed.bc.build_arm(),n["forearm_change_m"])
        arm.tool_offset_m+=route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m=n["height_mm"]/1000
        arm=search.prior.beam.registered.prior.wall.section_arm(arm,(50,70,source["wall_mm"]))
        if fixed.bc._digest(arm.model_dump(mode="json"))!=r["design_sha256"]:
            raise ValueError("Wrong fallback design")
        fallback=fixed.bc.solve_position(arm,goal,q,settings["position_tolerance_m"],settings["output_limits_nm"],
                                          settings["iterations_per_seed"],2700.)
        accepted=fallback["success"]
        after=fallback["retarget_q_rad"] if accepted else q
        coeff=search.prior.beam.coefficients(arm.link("forearm"))
        def observed(joints):
            pose=forward_kinematics(arm,joints)
            load=search.prior.beam.demand(arm,pose,source["wrench"],coeff)
            return (pose.tool_position()+load["tcp_displacement_base_m"]).tolist()
        before_xyz=observed(q)
        if before_xyz!=r["requery"]["tool_xyz"]:
            raise ValueError("Modeled loaded observation differs")
        after_xyz=observed(after)
        result.append(dict(pair_id=r["pair_id"],target_sha256=r["target_sha256"],seed_sha256=r["seed_sha256"],
             design_sha256=r["design_sha256"],start_q_sha256=r["q_sha256"],request_sha256=r["requery"]["request_sha256"],
             mode=mode,goal_xyz_m=goal,policy_command=None,accepted=accepted,ik=fallback,retained_q_rad=after,
             joint_change_rad=math.dist(q,after),loaded_before_error_m=math.dist(before_xyz,goal),
             loaded_after_error_m=math.dist(after_xyz,goal),within_loaded_goal_tolerance=math.dist(after_xyz,goal)<=settings["position_tolerance_m"]))
    return dict(schema="daedalus.arch_probe_policy_fallback.v1",sources=dict([SOURCE,prior.SOURCE,IK_SOURCE,search.sensitivity.SOURCE,route_file]),
                contract=source["contract"],task=source["task"],wrench=source["wrench"],rows=result,
                scope="Support gate dispatches the unchanged task goal to the registered rigid position IK. "
                "The fitted joint state is its seed. Rigid IK uses its archived 100 µm tolerance and illustrative "
                "unloaded gravity screen at 2700 kg/m³. Reevaluate static loaded TCP separately. No raw "
                "extrapolation issued, no fresh policy call, timing, collision or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
