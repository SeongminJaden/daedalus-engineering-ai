"""Four-pose refits on the feasible wrist-roll detours at prior encoder budgets."""
import json
import math

import numpy as np
from . import embodiment_behavior_clone_offroute as detour
from . import embodiment_behavior_clone_load_triples as triples

SOURCE=("embodiment-behavior-clone-offroute-v1.json",
        "edefdb848f58dfafa7a5fa47fb2ba8eb924e1e9f79563a466c336f94d44d5f15")


def study():
    matched=detour.previous.matched
    bias=matched.bias
    box=bias.independent
    env=box.shared.uncertainty.angles.PAIR.envelope
    load=env.fb.dynamics.load
    route=load(*SOURCE)
    baseline=load(*detour.previous.SOURCE)
    parent=load(*box.shared.uncertainty.SOURCE)
    if route["witness_source_sha256"]!=detour.previous.SOURCE[1] or baseline["exact_release_sha256"]!=box.shared.uncertainty.SOURCE[1]:
        raise ValueError("Changed load or motion evidence")
    cfg=load(*triples.PARENT)
    original=env.access.loaded.model.source.matched.inputs()[-2]
    arms=[env.access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    rho=env.access.loaded.model.source.DENSITY
    channels=cfg["channels"]
    threshold=2*cfg["per_reading_error_nm"]
    rates=sum(box.derivative_bounds(a,rho,channels,.3,.1) for a in arms)
    cases=[]
    for opt in sorted((r for r in route["cases"] if r["pareto"]),key=lambda r:r["offset_deg"]):
        if opt["joint"]!="j4_wrist_roll" or not opt["feasible"]:
            raise ValueError("Unexpected off-route candidate")
        for name,prior in parent["actual"].items():
            q=[*prior["q_rad"],opt["target_q_rad"]]
            exact=triples.screen(cfg,{i:{"q_rad":v} for i,v in enumerate(q)},[list(range(4))])[0]
            weights=np.abs(np.array(exact["projection_weights"]).reshape(4,2))
            rate=float(np.sum(weights*rates))*(1+1e-12)+1e-12
            cells={}
            for mode in ("fixed","pose_dependent"):
                budget=baseline["cases"][name][mode]["minimum_tested_witness_radius_deg"]
                lower=exact["margin_nm"]-rate*math.radians(budget)-1e-12
                search=bias.search(arms,rho,channels,dict(q_rad=q,witnesses=exact["witnesses"]),
                                   threshold,pose_dependent=mode=="pose_dependent",bound_deg=budget)
                initial_search=search
                if search["status"]!="overlap":
                    search=bias.search(arms,rho,channels,dict(q_rad=q,witnesses=exact["witnesses"]),
                                       threshold,pose_dependent=mode=="pose_dependent",bound_deg=budget,
                                       proposal_fraction=.999)
                if search["status"]=="overlap" and lower>0:
                    raise ValueError("Overlap contradicts separation certificate")
                cells[mode]=dict(prior_radius_deg=budget,conservative_margin_nm=lower,initial_search=initial_search,search=search,
                    verdict="separated" if lower>0 else search["status"])
            cases.append(dict(trajectory=name,offset_deg=opt["offset_deg"],added_motion_s=opt["added_motion_s"],
                q_rad=q,exact=exact,three_pose_exact_margin_nm=prior["margin_nm"],bounded=cells))
    return env.fb.bc.seal(dict(schema="daedalus.bc_detour_refit.v1",route_sha256=SOURCE[1],
        matched_source_sha256=detour.previous.SOURCE[1],achieved_pose_sha256=box.shared.uncertainty.SOURCE[1],
        overlap_threshold_nm=threshold,cases=cases,
        scope="Three achieved poses and one nominal detour pose in row order. Two model-specific loads "
              "over 200–300 g and ±100 mm persist across all eight readings. Search may refit masses, first "
              "moments and either a constant offset per wall or distinct offsets per pose. Apply the "
              "original model- and trajectory-specific three-pose witness radius. Positive derivative-based "
              "margin guarantees separation. Failed local search without a positive certificate remains "
              "unresolved. No simulated detour arrival or hardware evidence."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
