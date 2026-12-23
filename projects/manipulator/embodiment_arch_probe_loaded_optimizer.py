"""Bounded local joint updates scored by recomputed static loaded TCP error."""
import json
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_arch_probe_applied_correction as prior

SOURCE = ("embodiment-arch-probe-applied-correction-v1.json",
          "ea53eafabcf9d278e3e7ee61578e5ca116e1373c79800b63ac6cc54edeb6bf0d")
DAMPING = .01
STEP_RAD = .00025
SCALES = (1.,.5,.25,.125)
MAX_STEPS = 3
STOP_M = 1e-12


def optimize(arm,q,goal,wrench,coeff):
    def observe(state):
        pose = forward_kinematics(arm,state)
        load = prior.beam.demand(arm,pose,wrench,coeff)
        residual = (pose.tool_position()-goal)+load["tcp_displacement_base_m"]
        return dict(q_rad=state.tolist(),loaded_residual_m=residual.tolist(),
                    objective_m=float(np.linalg.norm(residual)),load=load)

    q = np.array(q,dtype=float)
    if not arm.within_limits(q,tol=0.) or not np.isfinite(q).all():
        raise ValueError("Invalid initial joints")
    initial = current = observe(q)
    accepted, trials = [], []
    status = "step_budget"
    for index in range(MAX_STEPS):
        if current["objective_m"] <= STOP_M:
            status = "objective_tolerance"
            break
        jac = position_jacobian(arm,q)
        delta = -jac.T @ np.linalg.solve(jac @ jac.T + DAMPING**2*np.eye(3),current["loaded_residual_m"])
        delta *= min(1., STEP_RAD/max(float(np.linalg.norm(delta)),np.finfo(float).tiny))
        for scale in SCALES:
            candidate = q+scale*delta
            legal = arm.within_limits(candidate,tol=0.)
            attempt = observe(candidate) if legal else None
            smaller = bool(attempt and attempt["objective_m"] < current["objective_m"])
            trials.append(dict(step=index+1,scale=scale,in_limits=bool(legal),accepted=smaller,
                               objective_m=None if attempt is None else attempt["objective_m"]))
            if smaller:
                q, current = candidate, attempt
                accepted.append(current)
                break
        else:
            status = "no_feasible_decrease"
            break
    if current["objective_m"] <= STOP_M:
        status = "objective_tolerance"
    return dict(initial=initial,final=current,accepted_steps=len(accepted),steps=accepted,trials=trials,status=status)


def study():
    fixed = prior.frontier.prior.support.grid.fixed
    src = fixed.load(*SOURCE)
    route_file = prior.frontier.prior.support.grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    if src["sources"][route_file[0]]!=route_file[1]:
        raise ValueError("Route digest mismatch")
    rows, coeffs, controls = [], {}, []
    for row in src["rows"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = row["height_mm"]/1000
        designs = []
        for design in row["designs"]:
            variant = prior.beam.registered.prior.wall.section_arm(arm,(50,70,design["wall_mm"]))
            if fixed.bc._digest(variant.model_dump(mode="json"))!=design["design_sha256"]:
                raise ValueError("Wall design differs")
            link = variant.link("forearm")
            key = fixed.bc._digest(link.model_dump(mode="json"))
            if key not in coeffs:
                coeffs[key]=prior.beam.coefficients(link)
            states = {}
            for method,old in design["states"].items():
                q = old["before"]["q_rad"]
                if fixed.bc._digest(q)!=old["q_sha256"]:
                    raise ValueError("Endpoint identity differs")
                result = optimize(variant,q,row["goal_m"],src["wrench"],coeffs[key])
                if result["initial"]["objective_m"]!=old["before"]["loaded_error_m"] or result["initial"]["load"]!=old["before"]["load"]:
                    raise ValueError("Objective or load baseline mismatch")
                states[method]=dict(q_sha256=old["q_sha256"],unconditional_objective_m=old["after"]["loaded_error_m"],**result)
                if not controls:
                    for scale in (0.,1e-6):
                        wrench=dict(src["wrench"])
                        for k in ("force_n","free_couple_nm"):
                            wrench[k]=(np.array(wrench[k])*scale).tolist()
                        # At this control target the rigid TCP already meets the goal.
                        goal=old["before"]["fk_xyz_m"]
                        controls.append(dict(design_sha256=design["design_sha256"],goal_m=goal,scale=scale,
                            result=optimize(variant,q,goal,wrench,coeffs[key])))
            designs.append(dict(wall_mm=design["wall_mm"],design_sha256=design["design_sha256"],states=states))
        rows.append(dict(**{k:v for k,v in row.items() if k!="designs"},designs=designs))
    return dict(schema="daedalus.arch_probe_loaded_optimizer.v1",sources=dict([SOURCE,route_file]),
                task=src["task"],policy_contract_sha256=src["policy_contract_sha256"],wrench=src["wrench"],
                protocol=dict(damping_m_per_rad=DAMPING,max_step_rad=STEP_RAD,max_steps=MAX_STEPS,
                              scales=SCALES,stop_m=STOP_M),controls=controls,rows=rows,
                scope="Objective is norm(FK + recomputed base-frame static beam displacement - goal). "
                "Rigid translational Jacobian proposes steps; the loaded objective accepts strict decreases. "
                "Local bounded static postprocessing only. No policy, dynamic, contact or physical replay.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
