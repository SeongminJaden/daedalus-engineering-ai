"""Replay one supported supervisory route: archived abstention followed by nonzero direct IK."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from . import embodiment_arch_probe_policy_fallback as fallback
from . import embodiment_arch_wrench_torque as torque

ACTIVE = ("embodiment-arch-probe-policy-fallback-v1.json",
          "419931bc8fd5bb9b317cbb5c19a47053f5c044ff9e54cb798bd26854afc1206a")
SITE = "x-6_z-6"


def study():
    search=fallback.prior.fidelity.search
    fixed=search.prior.frontier.prior.support.grid.fixed
    map_file=search.prior.frontier.prior.SOURCE
    roster_file=search.prior.frontier.prior.support.SOURCE
    route_file=search.prior.frontier.prior.support.grid.base.stock.SOURCE
    prior=fixed.load(*ACTIVE)
    source=fixed.load(*map_file)
    roster=fixed.load(*roster_file)
    route=fixed.load(*route_file)
    if (source["sources"][roster_file[0]]!=roster_file[1] or source["sources"][route_file[0]]!=route_file[1]
            or source["task"]!=prior["task"] or source["policy"]!=prior["contract"]
            or source["policy"]!=fallback.prior.clone.contract() or source["task"]["split"]!="held_out"):
        raise ValueError("Changed policy, task or design registration")
    case,=(c for c in source["cases"] if c["height_mm"]==171.5625 and c["forearm_change_m"]==0)
    seed_row,=(r for r in roster["cases"] if r["design_sha256"]==case["design_sha256"] and r["pair_id"]==case["pair_id"])
    site,=(s for s in case["sites"] if s["name"]==SITE)
    if site["status"]!="abstained" or site["response"] is not None or site["request"] is not None:
        raise ValueError("Expected a recorded abstention without policy inference")
    mode,goal=fallback.select(dict(hull_facet_violation_m=site["max_signed_facet_distance_m"],domain_decision="abstain",
                                   gated_response=site["response"],requery=dict(goal_xyz=site["goal_m"])),source["hull_tolerance_m"])
    q=seed_row["seed_rad"]
    arm=fixed.bc.build_arm()
    arm.tool_offset_m+=route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m=case["height_mm"]/1000
    if fixed.bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"] or fixed.bc._digest(q)!=case["seed_sha256"]:
        raise ValueError("Changed model or seed")
    cfg=site["direct_ik"]
    ik=fixed.bc.solve_position(arm,goal,q,cfg["position_tolerance_m"],cfg["output_limits_nm"],cfg["iterations_per_seed"],2700.)
    if ik!=cfg or not ik["success"]:
        raise ValueError("Nonzero reachable fallback did not reproduce")
    w=prior["wrench"]
    link=arm.link("forearm")
    density=get_material(link.genome.material_id).density_kg_m3
    coeff=search.prior.beam.coefficients(link)
    def evaluate(joints):
        pose=forward_kinematics(arm,joints)
        load=search.prior.beam.demand(arm,pose,w,coeff)
        loaded=pose.tool_position()+load["tcp_displacement_base_m"]
        hold=torque.gravity_torques(arm,joints,density)-torque.external_torque(
            arm,joints,w["force_n"],w["free_couple_nm"],w["offset_from_tcp_m"],frame=w["frame"])
        margin=np.asarray(cfg["output_limits_nm"])-abs(hold)
        return dict(q_rad=joints,q_sha256=fixed.bc._digest(joints),within_joint_limits=bool(arm.within_limits(joints,tol=0)),
                    rigid_xyz_m=pose.tool_position().tolist(),loaded_xyz_m=loaded.tolist(),rigid_error_m=math.dist(goal,pose.tool_position()),
                    loaded_error_m=math.dist(goal,loaded),static_hold_nm=hold.tolist(),illustrative_headroom_nm=margin.tolist(),
                    within_illustrative_caps=bool(np.all(margin>=0)))
    before,after=evaluate(q),evaluate(ik["retarget_q_rad"])
    if before["rigid_xyz_m"]!=case["observed_xyz_m"] or before["rigid_error_m"]<=cfg["position_tolerance_m"] or ik["iterations_used"]==0:
        raise ValueError("Expected the registered seed to require an IK move")
    return dict(schema="daedalus.arch_probe_active_fallback.v1",sources=dict([ACTIVE,map_file,roster_file,route_file]),
                task=source["task"],policy_contract_sha256=fixed.bc._digest(source["policy"]),pair_id=case["pair_id"],
                checkpoint_file_sha256=source["policy"]["checkpoint_file_sha256"],design_sha256=case["design_sha256"],
                site=SITE,target_m=goal,target_sha256=site["target_sha256"],seed_sha256=case["seed_sha256"],mode=mode,
                hull_violation_m=site["max_signed_facet_distance_m"],policy_command=None,ik=ik,before=before,after=after,
                joint_change_norm_rad=math.dist(q,ik["retarget_q_rad"]),wrench=w,static_hold_density_kg_m3=density,
                scope="First grid point in registered X/Z order on the nominal 4 mm arm and 171.5625 mm base. "
                "Gate uses archived rigid observation; IK uses its original 2700 kg/m³ gravity-only screen. "
                "Separately score incremental static beam displacement and wrench-loaded holding torque at "
                "material density against the same illustrative caps. Endpoint calculations only; no policy "
                "call, executed path, collision clearance or motor qualification.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
