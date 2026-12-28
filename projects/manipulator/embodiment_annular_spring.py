"""Fixed-motion passive shoulder spring screen for both annular arm sequences."""
import itertools
import json
import math

import numpy as np
from . import embodiment_annular_assist as assist


SOURCE = ("embodiment-annular-assist-v1.json",
          "4c9c82a3fec4bf23e8701275376385fba23033e03aade69bb96e3926551f22d8")
# Illustrative discrete settings around the prior 0.29 N m constant-assist control.
PRELOADS = (.29, .32, .35)
STIFFNESSES = (.5, 1.)
PRELOAD_TOL = .10
STIFFNESS_TOL = .10


def screen(q, t, last_angle, preload, stiffness, rms_cap, peak_cap,
           preload_tol=PRELOAD_TOL, stiffness_tol=STIFFNESS_TOL):
    q,t = np.asarray(q,dtype=float),np.asarray(t,dtype=float)
    if (q.ndim!=1 or not len(q) or q.shape!=t.shape or not np.isfinite([q,t]).all()
            or not all(math.isfinite(x) for x in (last_angle,preload,stiffness,rms_cap,peak_cap,preload_tol,stiffness_tol))
            or stiffness<=0 or preload<0 or min(rms_cap,peak_cap)<0 or not 0<=preload_tol<1 or not 0<=stiffness_tol<1):
        raise ValueError("Invalid trajectory, spring, limits or tolerances")
    corners=[]
    for ps,ks in itertools.product((1-preload_tol,1+preload_tol),(1-stiffness_tol,1+stiffness_tol)):
        p,k=preload*ps,stiffness*ks
        support=p-k*q
        motor=t-support
        minimum=min(float(support.min()),p-k*last_angle)
        rms=float(np.sqrt(np.mean(motor*motor)))
        peak=float(np.max(np.abs(motor)))
        checks=dict(positive_support=minimum>0,rms=rms<=rms_cap,peak=peak<=peak_cap)
        corners.append(dict(preload_nm=p, stiffness_nm_per_rad=k,free_angle_rad=p/k,
                            minimum_support_nm=minimum,rms_nm=rms,peak_nm=peak,checks=checks))
    return dict(corners=corners,passed=all(all(c["checks"].values()) for c in corners),
                failed_gates=sorted({key for c in corners for key,v in c["checks"].items() if not v}),
                worst_rms_nm=max(c["rms_nm"] for c in corners),worst_peak_nm=max(c["peak_nm"] for c in corners),
                minimum_support_nm=min(c["minimum_support_nm"] for c in corners))


def report(root=assist.seq.io.ROOT):
    seq=assist.seq
    refs=(SOURCE,seq.SECOND,seq.ARC,seq.prior.RETURN)
    old,second,first,ret=[seq.io.read(root,*r) for r in refs]
    if any(old["sources"][k]!=v for k,v in refs[1:]) or old["shoulder_axis"]!=2:
        raise ValueError("Wrong assist lineage")
    rms_cap=.995*old["rms_cap_nm"]
    peak_cap=old["peak_cap_nm"]
    loads={}
    lineage={}
    for arm,new in second["cases"].items():
        prior,back=first["cases"][arm],ret["cases"][arm]
        seq.chain(prior,back,new)
        runs=[s["run"] for s in prior["segments"]]+[back["run"]]+[s["run"] for s in new["segments"]]
        ids=[r["trace_sha256"] for r in runs]
        if ids!=old["arms"][arm]["trace_ids"] or back["design"]!=old["arms"][arm]["design"]:
            raise ValueError("Different plant or traces")
        rows=[row for run in runs for row in run["trace"][:-1]]
        q=[r["q_rad"][1] for r in rows]
        t=[r["command"]["applied_nm"][1] for r in rows]
        last=runs[-1]["trace"][-1]["q_rad"][1]
        if len(rows)!=192 or any(r["command"]["applied_nm"]!=r["command"]["requested_nm"] for r in rows):
            raise ValueError("Unexpected command roster")
        loads[arm]=(q,t,last)
        lineage[arm]=dict(design=back["design"],trace_ids=ids,angle_range_rad=[min(q+[last]),max(q+[last])])
    roster=[]
    for p,k in itertools.product(PRELOADS,STIFFNESSES):
        arms={arm:screen(*load,p,k,rms_cap,peak_cap) for arm,load in loads.items()}
        roster.append(dict(preload_nm=p,stiffness_nm_per_rad=k,nominal_free_angle_rad=p/k,
                           arms=arms,passed=all(v["passed"] for v in arms.values())))
    eligible=[(r["preload_nm"],r["stiffness_nm_per_rad"]) for r in roster if r["passed"]]
    return dict(schema="daedalus.annular-spring.v1",sources=dict(refs),lineage=lineage,
                stiffness_tolerance=STIFFNESS_TOL,preload_tolerance=PRELOAD_TOL,angle_datum_rad=0.,
                rms_cap_nm=rms_cap,peak_cap_nm=peak_cap,roster=roster,
                selection_order=["lowest nominal preload","lowest nominal stiffness"],
                selected=list(min(eligible)) if eligible else None,
                scope="Ideal torsion spring torque P-k*q (N m, rad) reacts against the parent link. "
                      "Constant build-level preload and stiffness errors vary independently within the box. "
                      "Motor RMS and absolute peak are convex in these parameters; support is affine. "
                      "Four corners suffice for this sampled screen. Observed left-edge angles and applied joint "
                      "loads are fixed; final angle also checked for support. Build tolerance ranges are illustrative. "
                      "No spring stock, attachment, mass, friction, travel stops, continuous trajectory, "
                      "assisted closed-loop run or thermal qualification.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
