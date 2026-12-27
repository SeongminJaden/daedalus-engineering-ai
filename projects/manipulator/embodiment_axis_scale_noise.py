"""Evaluate paired sensor-noise draws on an authenticated axis-scale calibration."""
import json
import math

import numpy as np
from . import embodiment_axis_scale_policy_adaptation as scale

demo, fmt = scale.demo, scale.fmt
CLEAN = ("embodiment-axis-scale-policy-adaptation-v1.json",
         "77ee8eab1e7052e4223e0b7671ab21a0b1ce9098180c64011abd57a04b95c879")
TRAIN_SEED = 6101
EVALUATION_SEEDS = (7103, 7109, 7121, 7127)
SIGMA_M = .001


def observations(rows, frame, seed):
    x = np.asarray([scale.local_observation(r,frame,scale.PLAN["sensor_scale_xyz"]) for r in rows])
    if seed is None:
        return x
    rng = np.random.Generator(np.random.PCG64(seed))
    return x+rng.normal(0,SIGMA_M,x.shape)


def summarize(rows):
    result = {}
    for key in rows[0]["error_m"]:
        vals = [r["error_m"][key] for r in rows if r["error_m"][key] is not None]
        result[key] = dict(issued=len(vals),abstained=len(rows)-len(vals),total=len(rows),
                           mean_issued_error_m=sum(vals)/len(vals) if vals else None,
                           max_issued_error_m=max(vals,default=None))
    return result


def report(root=fmt.ROOT):
    if TRAIN_SEED in EVALUATION_SEEDS or len(set(EVALUATION_SEEDS))!=len(EVALUATION_SEEDS):
        raise ValueError("Repeated evaluation or training seed")
    archive = fmt.read(root,*CLEAN)
    clean = archive["models"]["sensor_scale_xyz"]
    train,groups,radial = scale.regression.training(root)
    kernel = fmt.read(root,*scale.REGRESSION)["model"]
    if (fmt.digest(train)!=clean["body"]["train_rows"] or groups!=clean["body"]["training_groups"]
            or kernel["body"]["train_sha256"]!=fmt.digest(train)):
        raise ValueError("Calibration training group mismatch")
    plan = dict(parent_plan=fmt.digest(scale.PLAN),clean_source=CLEAN,training_seed=TRAIN_SEED,
                evaluation_seeds=EVALUATION_SEEDS,sigma_m=SIGMA_M,
                measurement="Add independent zero-mean Gaussian noise once to each local scaled displacement component; PCG64.",
                method="One fixed draw per lesson for fitting; one shared draw per lesson and evaluation seed across all policies.")
    x = observations(train,scale.PLAN["train_frame"],TRAIN_SEED)
    rot,_ = demo.frame(scale.PLAN["train_frame"])
    y = np.asarray([rot.T@demo.vec(r["label_m"]) for r in train])
    body = dict(clean["body"],case="noise_trained",noise_plan_sha256=fmt.digest(plan),
                training_pairs=fmt.digest([[a.tolist(),b.tolist()] for a,b in zip(x,y,strict=True)]),
                coefficients=scale.fit(x,y,radial["body"]["gain"]))
    noisy = dict(body=body,sha256=fmt.digest(body))
    evaluation,teacher = demo.load(root,demo.TEST,"teacher_sha256")
    if teacher!=radial["body"]["teacher"] or any(math.dist(e[k],t[k])<scale.PLAN["min_gap_m"]
            for k in ("goal_m","delta_m") for e in evaluation for t in train):
        raise ValueError("Invalid evaluation group")
    cases = []
    for seed in (None,*EVALUATION_SEEDS):
        rows = []
        for obs,e in zip(observations(evaluation,scale.PLAN["evaluation_frame"],seed),evaluation,strict=True):
            a = scale.commands(obs,clean,radial,kernel)
            b = scale.commands(obs,noisy,radial,kernel)
            commands = {}
            for policy in ("regression","radial"):
                commands["frozen_"+policy] = a["frozen_"+policy]
                commands["clean_"+policy] = a["adapted_"+policy]
                commands["noisy_"+policy] = b["adapted_"+policy]
            rows.append(dict(lesson_sha256=fmt.digest(e),observed_local_m=obs.tolist(),error_m={
                k:None if cmd is None else math.dist(cmd,e["label_m"]) for k,cmd in commands.items()}))
        cases.append(dict(seed=seed,rows=rows,summary=summarize(rows)))
    pooled = summarize([r for c in cases[1:] for r in c["rows"]])
    for k,v in pooled.items():
        means = [c["summary"][k]["mean_issued_error_m"] for c in cases[1:]
                 if c["summary"][k]["mean_issued_error_m"] is not None]
        v["range_of_seed_means_m"] = [min(means),max(means)] if means else None
    return dict(schema="daedalus.policy_axis_scale_noise.v1",plan=plan,plan_sha256=fmt.digest(plan),
                sources=dict(archive["sources"],**dict([CLEAN])),models=dict(clean=clean,noisy=noisy),
                training_lessons=len(train),evaluation_lessons=len(evaluation),cases=cases,pooled_noisy=pooled,
                physical_outcome=None,scope="Four independent synthetic noise draws on the same previously used 18 lessons. "
                "Ranges describe sampled seed means. One training noise realization; no uncertainty interval or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
