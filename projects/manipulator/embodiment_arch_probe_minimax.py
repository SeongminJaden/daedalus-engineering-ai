"""Bounded coordinate poll minimizing worst static loaded TCP error across five load scales."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_probe_load_scale as sensitivity

SOURCE = ("embodiment-arch-probe-load-scale-v1.json",
          "f10453b5412f1541b4beb032a2c575bd5585bad411bb262e552895a9d2f70296")
RADII_RAD = (2.5e-7,1.25e-7,6.25e-8,3.125e-8)
STOP_M = 1e-12
prior = sensitivity.optimizer.prior


def poll(q,observe,legal):
    q = np.array(q,dtype=float)
    if not np.isfinite(q).all() or not legal(q):
        raise ValueError("Invalid start")
    current = observe(q)
    initial = current
    rounds = []
    for radius in RADII_RAD:
        if current["worst_m"] <= STOP_M:
            break
        best_q,best = q,current
        legal_count = 0
        for axis in range(len(q)):
            for sign in (-1,1):
                candidate = q.copy()
                candidate[axis] += sign*radius
                if legal(candidate):
                    legal_count += 1
                    trial = observe(candidate)
                    if trial["worst_m"] < best["worst_m"]:
                        best_q,best = candidate,trial
        rounds.append(dict(radius_rad=radius,legal_candidates=legal_count,accepted=best is not current,
                           q_rad=best_q.tolist(),worst_m=best["worst_m"]))
        current,q = best,best_q
    status = ("objective_tolerance" if current["worst_m"]<=STOP_M else
              "no_feasible_decrease" if not any(r["accepted"] for r in rounds) else "poll_budget")
    return dict(initial=initial,final=current,final_q_rad=q.tolist(),rounds=rounds,status=status,
                accepted_steps=sum(r["accepted"] for r in rounds))


def metrics(errors):
    return dict(errors_m=list(errors),worst_m=float(max(errors)),mean_m=float(np.mean(errors)))


def evaluate(arm, q, goal, wrench, coeff):
    pose=forward_kinematics(arm,q)
    raw=pose.tool_position()-goal
    displacement=np.array(prior.beam.demand(arm,pose,wrench,coeff)["tcp_displacement_base_m"])
    # Linear elasticity at fixed q: both the force and free couple are scaled together.
    return metrics([float(np.linalg.norm(raw+s*displacement)) for s in sensitivity.SCALES])


def study():
    fixed=prior.frontier.prior.support.grid.fixed
    source=fixed.load(*SOURCE)
    parent=fixed.load(*sensitivity.SOURCE)
    route_file=prior.frontier.prior.support.grid.base.stock.SOURCE
    route=fixed.load(*route_file)
    if (source["sources"][sensitivity.SOURCE[0]]!=sensitivity.SOURCE[1] or
            source["sources"][route_file[0]]!=route_file[1] or source["task"]!=parent["task"] or
            source["policy_contract_sha256"]!=parent["policy_contract_sha256"] or
            [r["scale"] for r in source["wrenches"]]!=list(sensitivity.SCALES)):
        raise ValueError("Source or scale lineage mismatch")
    rows,coeffs,controls=[],{},[]
    for row,old in zip(source["rows"],parent["rows"],strict=True):
        metadata={k:v for k,v in row.items() if k!="designs"}
        if metadata!={k:v for k,v in old.items() if k!="designs"}:
            raise ValueError("Endpoint mismatch")
        arm=fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        arm.tool_offset_m+=route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m=row["height_mm"]/1000
        designs=[]
        for design,old_design in zip(row["designs"],old["designs"],strict=True):
            variant=prior.beam.registered.prior.wall.section_arm(arm,(50,70,design["wall_mm"]))
            if fixed.bc._digest(variant.model_dump(mode="json"))!=design["design_sha256"] or design["design_sha256"]!=old_design["design_sha256"]:
                raise ValueError("Design mismatch")
            link=variant.link("forearm")
            key=fixed.bc._digest(link.model_dump(mode="json"))
            if key not in coeffs:
                coeffs[key]=prior.beam.coefficients(link)
            states={}
            for method,archive in design["states"].items():
                q=old_design["states"][method]["final"]["q_rad"]
                if fixed.bc._digest(q)!=archive["optimized"]["q_sha256"]:
                    raise ValueError("Nominal optimum digest differs")
                compare={label:metrics([d["error_m"] for d in snap["demands"]]) for label,snap in archive.items()}
                def run(goal,wrench):
                    return poll(q,lambda p:evaluate(variant,p,goal,wrench,coeffs[key]),
                                lambda p:variant.within_limits(p,tol=0))
                result=run(row["goal_m"],parent["wrench"])
                if not np.allclose(result["initial"]["errors_m"],compare["optimized"]["errors_m"],atol=1e-18,rtol=0):
                    raise ValueError("Nominal baseline differs from explicit five-wrench replay")
                states[method]=dict(comparison=compare,initial_q_sha256=archive["optimized"]["q_sha256"],**result)
                if not controls:
                    for factor in (0.,1e-6):
                        w=dict(parent["wrench"])
                        for k in ("force_n","free_couple_nm"):
                            w[k]=(np.asarray(w[k])*factor).tolist()
                        goal=forward_kinematics(variant,q).tool_position().tolist()
                        controls.append(dict(scale=factor,design_sha256=design["design_sha256"],q_rad=q,
                                             goal_m=goal,result=run(goal,w)))
            designs.append(dict(wall_mm=design["wall_mm"],design_sha256=design["design_sha256"],states=states))
        rows.append(dict(**metadata,designs=designs))
    return dict(schema="daedalus.arch_probe_minimax.v1",sources=dict([SOURCE,sensitivity.SOURCE,route_file]),
                task=source["task"],policy_contract_sha256=source["policy_contract_sha256"],wrenches=source["wrenches"],
                scales=sensitivity.SCALES,radii_rad=RADII_RAD,stop_m=STOP_M,controls=controls,rows=rows,
                scope="Local coordinate poll from nominal optimum, 12 possible probes per radius. At each pose "
                "recompute FK and unit-scale static beam response; scale that linear response for five fixed "
                "wrenches. No dynamics, policy inference, collision check or global optimum claim.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
