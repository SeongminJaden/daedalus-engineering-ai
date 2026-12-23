"""Local minimum-norm counterstep for archived static tool displacement at fixed endpoint poses."""
import json

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_arch_probe_gauge_torque as torque


def correction(J, displacement):
    J = np.asarray(J,dtype=float)
    d = np.asarray(displacement,dtype=float)
    if J.shape != (3,6) or d.shape != (3,) or not np.isfinite(J).all() or not np.isfinite(d).all():
        raise ValueError("Expected finite translational Jacobian and displacement")
    u,s,vt = np.linalg.svd(J,full_matrices=False)
    cutoff = np.finfo(float).eps*max(J.shape)*s[0]
    rank = int(np.sum(s>cutoff))
    result = dict(singular_values_m_per_rad=s.tolist(),singular_value_cutoff=cutoff,rank=rank,
                  condition_number=None,joint_delta_rad=None,joint_delta_norm_rad=None,
                  norm_bounds_rad=None,uncancelled_displacement_m=None)
    if rank < 3:
        return result
    dq = -vt.T @ ((u.T @ d)/s)
    length = float(np.linalg.norm(d))
    result.update(condition_number=float(s[0]/s[-1]),joint_delta_rad=dq.tolist(),
                  joint_delta_norm_rad=float(np.linalg.norm(dq)),
                  norm_bounds_rad=[length/s[0],length/s[-1]],
                  uncancelled_displacement_m=(d+J@dq).tolist())
    return result


def study():
    frontier = torque.frontier
    fixed = frontier.prior.support.grid.fixed
    archived = fixed.load(*torque.SOURCE)
    mapped = fixed.load(*frontier.prior.SOURCE)
    route_file = frontier.prior.support.grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    if any(archived["sources"][f]!=h for f,h in (frontier.prior.SOURCE,route_file)):
        raise ValueError("Reference archive mismatch")
    rows = []
    for src in archived["rows"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),src["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = src["height_mm"]/1000
        record, = (r for r in mapped["cases"] if r["design_sha256"]==src["design_sha256"])
        site, = (s for s in record["sites"] if s["target_sha256"]==src["target_sha256"])
        if (fixed.bc._digest(arm.model_dump(mode="json"))!=src["design_sha256"] or
                record["seed_sha256"]!=src["seed_sha256"] or fixed.bc._digest(site["response"])!=src["response_sha256"]):
            raise ValueError("State or policy response mismatch")
        designs = []
        for candidate in src["candidates"]:
            wall = candidate["wall_mm"]
            if wall not in (2,3,4):
                continue
            variant = frontier.prior.beam.registered.prior.wall.section_arm(arm,(50,70,wall))
            if fixed.bc._digest(variant.model_dump(mode="json"))!=candidate["design_sha256"]:
                raise ValueError("Wall design mismatch")
            states = {}
            for method,q in (("clone",site["increment"]["q_after_rad"]),("direct_ik",site["direct_ik"]["retarget_q_rad"])):
                prev = candidate["states"][method]
                if fixed.bc._digest(q)!=prev["q_sha256"]:
                    raise ValueError("Archived pose mismatch")
                fk = forward_kinematics(variant,q).tool_position()
                raw = fk-np.asarray(src["goal_m"])
                d = np.asarray(prev["load"]["tcp_displacement_base_m"])
                J = position_jacobian(variant,q)
                result = correction(J,d)
                corrected = within = None
                if result["rank"]==3:
                    corrected = (raw+np.asarray(result["uncancelled_displacement_m"])).tolist()
                    within = bool(variant.within_limits(np.asarray(q)+result["joint_delta_rad"],tol=0))
                states[method] = dict(q_sha256=prev["q_sha256"],raw_residual_m=raw.tolist(),
                    static_displacement_m=d.tolist(),uncorrected_loaded_residual_m=(raw+d).tolist(),
                    linearized_corrected_residual_m=corrected,proposed_step_within_joint_limits=within,**result)
            designs.append(dict(wall_mm=wall,design_sha256=candidate["design_sha256"],states=states))
        rows.append(dict(**{k:v for k,v in src.items() if k not in ("candidates","least_tested_eligible_wall_mm")},
                         designs=designs))
    return dict(schema="daedalus.arch_probe_elastic_correction.v1",sources=dict([torque.SOURCE,frontier.prior.SOURCE,route_file]),
                task=archived["task"],policy_contract_sha256=archived["policy_contract_sha256"],wrench=archived["wrench"],rows=rows,
                scope="Linearized, translation-only minimum joint norm counterstep to cancel the signed "
                "base-frame displacement of a clamped forearm with rigid distal links. Residual is achieved "
                "minus target. Displacement held constant at original q; intrinsic FK target error retained. "
                "No policy call, new IK solve, load recomputation, controller replay or hardware validation.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
