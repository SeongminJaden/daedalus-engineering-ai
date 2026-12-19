"""Size elastic root support for paired distal transverse force samples."""
import json
import numpy as np

from .embodiment_fixture_distributed import loads
from .embodiment_fixture_load import ROOT, load_spec
from .embodiment_fixture_resultant_budget import SOURCE, PLANES, solve
from .embodiment_fixture_tracked_pair import CANDIDATE_SHA, frozen, summarize
from .embodiment_fixture_wrench import frozen_arms


def compare(samples, length, rigid, budget):
    rank = {"no_load":0,"finite":1,"beyond_finite_float_range":2,"rigid_only":3,"infeasible":4}
    def order(result):
        return (rank[result["status"]],result["minimum_common_stiffness_nm_rad"] or 0.,result["rigid_resultant_m"])
    assessed = [(s,solve(length,rigid,s["forces_n"],budget)) for s in samples]
    witness,result = max(assessed,key=lambda pair:order(pair[1]))
    components = {p:max(samples,key=lambda s:abs(s["forces_n"][p])) for p in PLANES}
    envelope = {p:abs(components[p]["forces_n"][p]) for p in PLANES}
    return dict(sample_count=len(samples),paired=dict(witness=witness,result=result),
                componentwise=dict(witness_by_axis=components,result=solve(length,rigid,envelope,budget),
                                   magnitudes_cooccur=any(all(abs(s["forces_n"][p])==envelope[p] for p in PLANES) for s in samples)))


def study():
    trace=frozen("embodiment-fixture-tracked-load-v1.json",CANDIDATE_SHA)
    verified=summarize(trace)
    src=frozen("embodiment-fixture-joint-compliance-v1.json",SOURCE)
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    choice,arm=next((c,a) for r,c,a in frozen_arms() if r==trace["role"])
    if not choice["design_sha256"]==trace["design_sha256"]==src["design_sha256"]:
        raise ValueError("Beam and trace design differ")
    clamp,=(r for r in src["cases"] if r["root_model"]=="rigid")
    rigid={p:r["total_m_per_n"] for p,r in clamp["planes"].items()}
    samples=[]
    for state in trace["states"]:
        q,v,a=(np.array(state[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        force=loads(arm,q,v,a,trace["physical_payload_kg"],spec["controller"]["known_payload_center_tool_m"])["distal_force_n"]
        samples.append(dict(tick=state["tick"],time_s=state["time_s"],forces_n=dict(zip(PLANES,force[1:],strict=True))))
    budget=1e-6
    return dict(schema="daedalus.fixture_trace_budget.v1",source_sha256=CANDIDATE_SHA,trace_sha256=verified["trace_sha256"],
                compliance_source_sha256=SOURCE,task_id=trace["task_id"],design_sha256=src["design_sha256"],
                velocity_phase=trace["velocity_phase"],protocol=trace["protocol"],budget_m=budget,
                periods={key:compare(rows,src["length_m"],rigid,budget) for key,rows in
                         (("transfer",samples[:384]),("hold",samples[384:]),("entire_trace",samples))},
                scope="Signed local Y/Z resultant of modeled downstream gravity and rigid inertial forces, applied "
                      "as a pure force at the forearm tip. Excludes distal tip moment, axial force and forearm distributed "
                      "loads. Incremental static principal-plane compliance only, 192 Hz samples on [0,4) s. "
                      "The independent magnitude envelope can combine forces from different times.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
