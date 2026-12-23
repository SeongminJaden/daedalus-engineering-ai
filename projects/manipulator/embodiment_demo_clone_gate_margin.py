"""Static sensitivity of recorded synthetic development requests to base-frame tool-X error.

Each request is perturbed independently. The goal, physical pose, training displacements
and frozen checkpoint stay fixed. A positive tool-X error subtracts the same distance
from the X component of the displacement presented to the gate. Maximum signed facet
distance is the gate statistic; outside corners it can differ from Euclidean distance
to the hull. No fallback trajectory is propagated or sensor accuracy inferred.
"""
import hashlib
import json

import numpy as np
from . import embodiment_demo_clone_gate as gate

PARENT = "embodiment-demo-clone-gate-v1.json"
SHA256 = "8b14489b903f25b3e5ca241e858c87e54db754cc0dd5c2fba7ac2a189bac400e"
AXIS = np.array([1.,0.,0.])
OFFSETS_M = (-.001,-.00025,0.,.00025,.001)


def probe(request, offset):
    if request!=gate.adapter.make_request(request["tool_xyz"],request["goal_xyz"]):
        raise ValueError("Source request digest mismatch")
    perturbed=gate.adapter.make_request((request["tool_xyz"]+AXIS*offset).tolist(),request["goal_xyz"])
    result=gate.gated_infer(perturbed)
    return dict(tool_offset_m=offset,request_sha256=perturbed["request_sha256"],status=result["status"],
                facet_distance_m=result["max_signed_facet_distance_m"],
                response_sha256=gate.sim._digest(result["clone_response"]) if result["clone_response"] else None)


def controls():
    train=json.loads((gate.data/gate.adapter.bc.TRAIN).read_bytes())
    points=[np.subtract(s["goal_xyz"],s["tool_xyz"]) for e in train["episodes"] for s in e["samples"]]
    center=np.mean(np.unique(points,axis=0),axis=0)
    planes=gate._planes()
    slopes=planes[:,:3]@AXIS
    forward=slopes>0
    distance=min(-(planes[forward,:3]@center+planes[forward,3])/slopes[forward])
    req=gate.adapter.make_request([0.,0.,0.],(center+distance*AXIS).tolist())
    return dict(construction="Unique training-point centroid projected onto first hull face along base +X.",
                boundary_request=req,probes=[probe(req,x) for x in (-1e-6,0.,1e-6)])


def study():
    raw=(gate.data/PARENT).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError("Unexpected source archive")
    source=json.loads(raw)
    if source["split"]!="development" or source["gate_version"]!=gate.GATE:
        raise ValueError("Unexpected split or gate")
    cases=[]
    for run in source["runs"]:
        for row in run["rows"]:
            req=row["request"]
            baseline=row["decision"]
            results=[probe(req,x) for x in OFFSETS_M]
            control=results[OFFSETS_M.index(0.)]
            expected_hash=gate.sim._digest(baseline["clone_response"]) if baseline["clone_response"] else None
            if (control["request_sha256"]!=req["request_sha256"] or control["status"]!=baseline["status"]
                    or control["facet_distance_m"]!=baseline["max_signed_facet_distance_m"]
                    or control["response_sha256"]!=expected_hash):
                raise ValueError("Zero perturbation differs from archived decision")
            cases.append(dict(change_m=run["change_m"],design_sha256=run["design_sha256"],
                              trace_sha256=run["trace_sha256"],tick=row["tick"],time_s=row["time_s"],
                              source_request=req,baseline_status=baseline["status"],probes=results))
    summary=[]
    for i,x in enumerate(OFFSETS_M):
        new=[c["probes"][i]["status"] for c in cases]
        summary.append(dict(tool_offset_m=x,issued=new.count("issued"),
                            gained=sum(s=="issued" and c["baseline_status"]!="issued" for c,s in zip(cases,new)),
                            lost=sum(s!="issued" and c["baseline_status"]=="issued" for c,s in zip(cases,new))))
    return dict(schema="daedalus.demo_clone_gate_margin.v1",sources={PARENT:SHA256,**source["sources"]},
                demo_id=source["demo_id"],split=source["split"],trajectory_group_id=source["trajectory_group_id"],
                gate=gate.GATE,tolerance_m=gate.EPS_M,direction_arm_base=AXIS.tolist(),scope=__doc__,
                controls=controls(),summary=summary,cases=cases,cases_sha256=gate.sim._digest(cases))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
