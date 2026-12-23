"""Apply each archived counterstep once and reevaluate FK and the static beam wrench."""
import json
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_arch_probe_elastic_correction as previous

frontier = previous.torque.frontier
beam = frontier.prior.beam
SOURCE = ("embodiment-arch-probe-elastic-correction-v1.json",
          "1a20a62d41b0e2b07e2225ac558ae2fec890ce88fef220882c3718e7b80185d7")


def apply(arm, q, delta, goal, wrench, coeff):
    after = np.asarray(q)+delta
    if not all(arm.within_limits(state,tol=0) for state in (q,after)):
        raise ValueError("Counterstep exceeds registered joint limits")
    observations = []
    for state in (q,after):
        pose = forward_kinematics(arm,state)
        load = beam.demand(arm,pose,wrench,coeff)
        raw = pose.tool_position()-goal
        loaded = raw+load["tcp_displacement_base_m"]
        observations.append(dict(q_rad=list(state),fk_xyz_m=pose.tool_position().tolist(),load=load,
                                 raw_residual_m=raw.tolist(),loaded_residual_m=loaded.tolist(),
                                 loaded_error_m=float(np.linalg.norm(loaded))))
    before, changed = observations
    attained = np.subtract(changed["fk_xyz_m"],before["fk_xyz_m"])
    remaining = attained+changed["load"]["tcp_displacement_base_m"]
    return dict(before=before,after=changed,joint_delta_rad=list(delta),joint_delta_norm_rad=float(np.linalg.norm(delta)),
                fk_shift_m=attained.tolist(),loaded_minus_original_rigid_m=remaining.tolist(),
                loaded_error_change_m=changed["loaded_error_m"]-before["loaded_error_m"])


def study():
    fixed = frontier.prior.support.grid.fixed
    source = fixed.load(*SOURCE)
    map_file = frontier.prior.SOURCE
    route_file = frontier.prior.support.grid.base.stock.SOURCE
    mapped = fixed.load(*map_file)
    route = fixed.load(*route_file)
    if any(source["sources"][n]!=h for n,h in (map_file,route_file)):
        raise ValueError("Archive lineage differs")
    coeffs,rows,controls = {},[],[]
    for parent in source["rows"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),parent["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = parent["height_mm"]/1000
        record, = (c for c in mapped["cases"] if c["design_sha256"]==parent["design_sha256"])
        site, = (s for s in record["sites"] if s["target_sha256"]==parent["target_sha256"])
        if fixed.bc._digest(site["response"])!=parent["response_sha256"] or record["seed_sha256"]!=parent["seed_sha256"]:
            raise ValueError("Policy or seed lineage mismatch")
        designs = []
        for c in parent["designs"]:
            variant = beam.registered.prior.wall.section_arm(arm,(50,70,c["wall_mm"]))
            if fixed.bc._digest(variant.model_dump(mode="json"))!=c["design_sha256"]:
                raise ValueError("Gauge design mismatch")
            link = variant.link("forearm")
            key = fixed.bc._digest(link.model_dump(mode="json"))
            if key not in coeffs:
                coeffs[key] = beam.coefficients(link)
            states = {}
            for m,q in (("clone",site["increment"]["q_after_rad"]),("direct_ik",site["direct_ik"]["retarget_q_rad"])):
                ref = c["states"][m]
                if fixed.bc._digest(q)!=ref["q_sha256"]:
                    raise ValueError("Joint state mismatch")
                result = apply(variant,q,ref["joint_delta_rad"],site["goal_m"],source["wrench"],coeffs[key])
                if (result["before"]["loaded_residual_m"]!=ref["uncorrected_loaded_residual_m"]
                        or result["before"]["raw_residual_m"]!=ref["raw_residual_m"]
                        or result["before"]["load"]["tcp_displacement_base_m"]!=ref["static_displacement_m"]):
                    raise ValueError("Baseline FK/beam sign or inputs differ")
                if np.dot(result["fk_shift_m"],ref["static_displacement_m"]) >= 0:
                    raise ValueError("Actual rigid counterstep did not oppose archived displacement")
                states[m] = dict(q_sha256=ref["q_sha256"],**result)
                if not controls:
                    for scale in (0.,1e-6):
                        wrench = dict(source["wrench"])
                        for k in ("force_n","free_couple_nm"):
                            wrench[k] = (np.asarray(wrench[k])*scale).tolist()
                        small = np.asarray(ref["joint_delta_rad"])*scale
                        controls.append(dict(scale=scale, design_sha256=c["design_sha256"],q_sha256=ref["q_sha256"],
                            target_sha256=parent["target_sha256"],**apply(variant,q,small,site["goal_m"],wrench,coeffs[key])))
            designs.append(dict(wall_mm=c["wall_mm"],design_sha256=c["design_sha256"],states=states))
        rows.append(dict(**{k:v for k,v in parent.items() if k!="designs"},designs=designs))
    return dict(schema="daedalus.arch_probe_applied_correction.v1",sources=dict([SOURCE,map_file,route_file]),
                task=source["task"],policy_contract_sha256=source["policy_contract_sha256"],wrench=source["wrench"],
                controls=controls,rows=rows,scope="Single virtual joint step, with tool-local load rotated at new rigid pose "
                "and static clamped forearm beam reevaluated. Target residual equals achieved minus goal. "
                "Zero and near-zero controls proportionally scale the force, couple and counterstep. "
                "No physical motion, equilibrium iteration, dynamics, inference or collision check.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
