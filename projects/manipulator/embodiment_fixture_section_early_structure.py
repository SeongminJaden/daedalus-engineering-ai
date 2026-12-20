"""Tracked heavy forearm structural screen after the frozen early-only payload update."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from .embodiment_fixture_section_trace import SECTIONS,ref,trial,assess,BEAM_SHA
from .embodiment_fixture_section_early_phase import ZERO_SHA,record
from .embodiment_fixture_section_weighted import HALF_SHA
from .embodiment_fixture_section_residual import TRACE_SHA


def replay(cell):
    task,phase,source,reference_k,k,budget=cell
    states=[]
    digest=hashlib.sha256()
    def capture(i,sub,q,v,a,tau):
        tick=2*i+sub
        if tick!=len(states):
            raise ValueError("Noncontiguous samples")
        states.append(dict(tick=tick,time_s=tick/192,q_rad=q.tolist(),velocity_rad_s=v.tolist(),
                           acceleration_rad_s2=a.tolist(),applied_nm=tau.tolist()))
        if i<192:
            record(digest,[i,sub,q.tolist(),v.tolist(),a.tolist(),tau.tolist()])
    heavy=SECTIONS[-1]
    run=trial(heavy,task_id=task,velocity_phase=phase,retain_early_mass=True,predictor_uses_plant=True,
              torque_uses_plant=True,estimator_uses_plant=True,plant_sample=capture)
    if len(states)!=768 or run!=source["early_only"] or digest.hexdigest()!=source["prehold_sha256"]:
        raise ValueError("Early-only replay differs from frozen control")
    spec=ref.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    arm,definition,_=ref.inputs("candidate",task)
    mesh=ref.frozen("embodiment-fixture-beam-convergence-v1.json",BEAM_SHA)
    struct=assess(arm,heavy,dict(states=states,physical_payload_kg=spec["evaluator_only"]["physical_payload_kg"]),
                  spec["controller"]["known_payload_center_tool_m"],mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"],k,budget)
    return dict(task_id=task,task_sha256=definition["task_sha256"],velocity_phase=phase,sample_count=len(states),
                trace_sha256=hashlib.sha256(json.dumps(states,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest(),
                exact_rigid_replay=True,prehold_sha256=digest.hexdigest(),rigid_dwell=run["criterion"],structure=struct,
                stiffness_change_vs_row02_blend_nm_rad=struct["minimum_nm_rad"]-reference_k if struct["finite_solution"] else None)


def study():
    priors={0.:ref.frozen("embodiment-fixture-section-early-hold-v1.json",ZERO_SHA),
            .5:ref.frozen("embodiment-fixture-section-early-phase-v1.json",HALF_SHA)}
    reference=ref.frozen("embodiment-fixture-section-trace-v1.json",TRACE_SHA)
    ref_k=reference["tracked"]["minimum_nm_rad"]
    k,budget=reference["specified_support_nm_rad"],reference["budget_m"]
    cells=[(r["task_id"],phase,r,ref_k,k,budget) for phase,p in priors.items() for r in p["cases"]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(replay,cells))
    low=max((r["structure"]["minimum_nm_rad"] or 0.) for r in rows)
    feasible=all(r["structure"]["finite_solution"] and (r["structure"]["maximum_nm_rad"] is None or
                 low<=r["structure"]["maximum_nm_rad"]) for r in rows)
    return dict(schema="daedalus.fixture_section_early_structure.v1",split="development",source_sha256=[ZERO_SHA,HALF_SHA,TRACE_SHA],
                prior_row02_zero_blend_nm_rad=ref_k,specified_support_nm_rad=k,budget_m=budget,cases=rows,
                common_minimum_nm_rad=low if feasible else None,scope="One-way equivalent-static load estimates at "
                "192 Hz on four early-only rigid trajectories. Rigid dwell is an independent result. No "
                "continuous-time, hardware or flexible tracking qualification.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
