"""Train a local axis-scale input adapter for two sealed Cartesian command policies."""
import json
import math

import numpy as np
from . import embodiment_frozen_cartesian_regression as regression

demo = regression.adapter
fmt = demo.fmt
REGRESSION = ("embodiment-frozen-cartesian-regression-v1.json",
              "6dc703d21e931ba1eeeef9a97d7c9c96a7e9860401fb56187b072868d9687e0e")
PLAN = dict(sensor_scale_xyz=[1.05,.97,1.02], identity_control=[1.,1.,1.],
            train_frame=demo.TRAIN_FRAME, evaluation_frame=demo.TEST_FRAME,
            evaluation_source=demo.TEST, min_gap_m=.004,
            method="Per-axis zero-intercept least squares, relative sensor displacement to teacher delta divided by sealed radial gain.")


def local_observation(row, frame, scales):
    rotation,_ = demo.frame(frame)
    return np.asarray(scales)*(rotation.T@(demo.vec(row["goal_m"])-demo.vec(row["tool_m"])))


def fit(inputs, labels, gain):
    x,y = np.asarray(inputs),np.asarray(labels)
    if (x.ndim!=2 or x.shape[1:]!=(3,) or x.shape!=y.shape or not np.isfinite(x).all()
            or not np.isfinite(y).all() or not math.isfinite(gain) or gain<=0):
        raise ValueError("Invalid calibration pairs")
    energy = np.sum(x*x,axis=0)
    if np.min(energy)<=1e-15:
        raise ValueError("Unexcited calibration axis")
    coeff = np.sum(x*y,axis=0)/(gain*energy)
    if np.any(coeff<=0):
        raise ValueError("Expected positive sensor scales")
    return coeff.tolist()


def commands(obs, model, radial, kernel):
    b = model["body"]
    if (fmt.digest(b)!=model["sha256"] or b["plan_sha256"]!=fmt.digest(PLAN) or b["parents"]!=[radial["sha256"],kernel["sha256"]]
            or fmt.digest(radial["body"])!=radial["sha256"] or fmt.digest(kernel["body"])!=kernel["sha256"]):
        raise ValueError("Changed policy or calibration")
    rot,_ = demo.frame(PLAN["evaluation_frame"])
    out = {}
    for mode,local in (("frozen",obs),("adapted",np.asarray(b["coefficients"])*obs)):
        delta = rot@local
        # Send both policies the same decoded base-frame displacement, in their native units.
        radial_cmd = demo.predict(radial,[0.,0.,0.],(1000*local).tolist(),PLAN["evaluation_frame"])["radial"]
        offset = np.asarray(PLAN["evaluation_frame"]["translation_m"])
        out[mode+"_radial"] = None if radial_cmd is None else (np.asarray(radial_cmd)-offset).tolist()
        out[mode+"_regression"] = regression.predict(kernel,delta)
    return out


def report(root=fmt.ROOT):
    rows,groups,radial = regression.training(root)
    doc = fmt.read(root,*REGRESSION)
    kernel = doc["model"]
    if kernel["body"]["train_sha256"]!=fmt.digest(rows) or doc["frozen_baseline_sha256"]!=radial["sha256"]:
        raise ValueError("Different training records or parent")
    rotation,_ = demo.frame(PLAN["train_frame"])
    labels = [rotation.T@demo.vec(r["label_m"]) for r in rows]
    models = {}
    for case in ("identity_control","sensor_scale_xyz"):
        inputs = [local_observation(r,PLAN["train_frame"],PLAN[case]) for r in rows]
        body = dict(schema="daedalus.local_axis_scale.v1",train_rows=fmt.digest(rows),training_groups=groups,
                    training_pairs=fmt.digest([[x.tolist(),y.tolist()] for x,y in zip(inputs,labels,strict=True)]),
                    parents=[radial["sha256"],kernel["sha256"]],case=case,plan_sha256=fmt.digest(PLAN),
                    coefficients=fit(inputs,labels,radial["body"]["gain"]))
        models[case] = dict(body=body,sha256=fmt.digest(body))
    held,teacher = demo.load(root,demo.TEST,"teacher_sha256")
    if teacher!=radial["body"]["teacher"]:
        raise ValueError("Different evaluation teacher")
    results = {}
    for case,model in models.items():
        scored = []
        for r in held:
            gaps = {k:min(math.dist(r[k],t[k]) for t in rows) for k in ("delta_m","goal_m")}
            if min(gaps.values())<PLAN["min_gap_m"]:
                raise ValueError("Training and evaluation overlap")
            act = commands(local_observation(r,PLAN["evaluation_frame"],PLAN[case]),model,radial,kernel)
            errors = {k:None if cmd is None else math.dist(cmd,r["label_m"]) for k,cmd in act.items()}
            scored.append(dict(lesson=fmt.digest(r),separation_m=gaps,commands_m=act,errors_m=errors))
        summary = {}
        for key in scored[0]["errors_m"]:
            errors = [r["errors_m"][key] for r in scored if r["errors_m"][key] is not None]
            summary[key] = dict(total=len(scored),issued=len(errors),abstained=len(scored)-len(errors),
                                mean_issued_error_m=sum(errors)/len(errors) if errors else None,
                                max_issued_error_m=max(errors,default=None))
        results[case] = dict(rows=scored,summary=summary)
    return dict(schema="daedalus.policy_axis_scale_transfer.v1",plan=PLAN,plan_sha256=fmt.digest(PLAN),
                sources=dict((REGRESSION,demo.TRAIN,regression.SLIDES,regression.CUBE,demo.TEST)),
                models=models,training_count=len(rows),results=results,physical_outcome=None,
                scope="Noiseless synthetic local axis scaling applied before decoding in two distinct jig frames. "
                      "Evaluation curriculum withheld from calibration, previously studied with a shared synthetic teacher. "
                      "Only command errors and support assessed; motion and hardware unobserved.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
