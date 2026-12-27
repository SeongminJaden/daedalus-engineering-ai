"""Fit a displacement trend and residual kernel on the frozen synthetic training roster."""
import json
import math
import numpy as np
from scipy.spatial.distance import cdist
from . import embodiment_frozen_cartesian_regression as prior

fmt=prior.fmt
FROZEN=("embodiment-frozen-cartesian-regression-v1.json","6dc703d21e931ba1eeeef9a97d7c9c96a7e9860401fb56187b072868d9687e0e")
DOWEL=("embodiment-dowel-gauge-replay-v1.json","cca6c10c3283863a50ef115b286485fe4815803dd1b07ada0f708c0ab2ea4e07")
PLAN=dict(method="isotropic least-squares trend followed by the existing zero-mean Gaussian ridge on residual labels",
          inference="same maximum training radius; no extrapolation",evaluation_gap_m=.004,
          evaluation_groups=["cap-plunger teacher lessons","two dowel-gauge marks"],physical_replay=False)


def fit(rows, frozen):
    b=frozen["body"]
    if fmt.digest(b)!=frozen["sha256"] or b["train_sha256"]!=fmt.digest(rows):
        raise ValueError("Training labels or frozen source changed")
    x=np.asarray([prior.adapter.vec(r["delta_m"]) for r in rows])
    y=np.asarray([prior.adapter.vec(r["label_m"]) for r in rows])
    gain=float(np.sum(x*y)/np.sum(x*x))
    residual=y-gain*x
    gram=np.exp(-cdist(x,x,"sqeuclidean")/(2*b["width_m"]**2))
    weights=np.linalg.solve(gram + prior.PLAN["ridge"]*np.eye(len(x)),residual)
    body=dict(b,plan=dict(prior.PLAN,adapter=PLAN["method"]),weights_m=weights.round(13).tolist(),
              gain=gain,parent_sha256=frozen["sha256"],max_training_residual_m=float(np.max(np.linalg.norm(residual,axis=1))))
    return dict(body=body,sha256=fmt.digest(body))


def predict(model,delta):
    adjustment=prior.predict(model,delta)
    if adjustment is None:
        return None
    return (np.asarray(adjustment)+model["body"]["gain"]*np.asarray(delta)).tolist()


def training(root):
    rows,groups,radial=prior.training(root)
    frozen=prior.fit(rows,groups)
    return rows,frozen,fit(rows,frozen),radial


def score(rows, training_rows, frozen, adapted, radial):
    result=[]
    for row in rows:
        tool,goal=map(prior.adapter.vec,(row["tool_m"],row["goal_m"]))
        delta=goal-tool
        goal_gap=min(math.dist(goal,r["goal_m"]) for r in training_rows)
        delta_gap=min(math.dist(delta,r["delta_m"]) for r in training_rows)
        eligible=min(goal_gap,delta_gap)>=PLAN["evaluation_gap_m"]
        actions=dict(kernel=None,trend_kernel=None,radial=None)
        if eligible:
            # Use the established radial implementation, including its frame transform/support.
            archive_score=prior.score(frozen,radial,training_rows,row)
            actions.update(kernel=archive_score["command_delta_m"]["regression"],
                           radial=archive_score["command_delta_m"]["radial"],trend_kernel=predict(adapted,delta))
        errors={k:math.dist(v,row["label_m"]) if v is not None else None for k,v in actions.items()}
        result.append(dict(request_sha256=fmt.digest([row["goal_m"],row["tool_m"]]),tool_m=row["tool_m"],
                           goal_m=row["goal_m"],label_m=row["label_m"],training_goal_gap_m=goal_gap,
                           training_delta_gap_m=delta_gap,eligible=eligible,commands_m=actions,errors_m=errors,
                           physical_outcome=None))
    summary={}
    for mode in ("kernel","trend_kernel","radial"):
        values=[r["errors_m"][mode] for r in result if r["errors_m"][mode] is not None]
        summary[mode]=dict(required=len(result),excluded=sum(not r["eligible"] for r in result),
                           abstained=sum(r["eligible"] and r["commands_m"][mode] is None for r in result),
                           issued=len(values),mean_error_m=sum(values)/len(values) if values else None,
                           max_error_m=max(values,default=None))
    return dict(rows=result,summary=summary)


def report(root=fmt.ROOT):
    rows,frozen,adapted,radial=training(root)
    # Evaluation files are opened only after freezing both model bodies.
    historical=fmt.read(root,*FROZEN)
    if historical["model"]!=frozen or historical["frozen_baseline_sha256"]!=radial["sha256"]:
        raise ValueError("Different frozen comparator")
    lessons,teacher=prior.adapter.load(root,prior.adapter.TEST,"teacher_sha256")
    if teacher!=radial["body"]["teacher"]:
        raise ValueError("Different teacher")
    dowel=fmt.read(root,*DOWEL)
    p=dowel["protocol"]
    if fmt.digest(p)!=dowel["protocol_sha256"] or len(dowel["trials"])!=len(p["goals_m"]) or len(p["goals_m"])!=2:
        raise ValueError("Changed dowel roster")
    marks=[]
    for trial,goal in zip(dowel["trials"],p["goals_m"],strict=True):
        r=trial["outcome"]
        if r["goal_m"]!=goal or fmt.digest(r["start"])!=p["release_sha256"]:
            raise ValueError("Different achieved dowel start")
        marks.append(dict(goal_m=goal,tool_m=r["tool_m"],label_m=np.subtract(goal,r["tool_m"]).tolist()))
    groups={}
    for key,data,label in (("cap_plunger",lessons,"archived synthetic teacher action"),
                           ("dowel_gauge",marks,"desired geometric displacement, not a measured teacher action")):
        groups[key]=dict(label=label,**score(data,rows,frozen,adapted,radial))
    return dict(schema="daedalus.trend_residual_policy.v1",plan=PLAN,plan_sha256=fmt.digest(PLAN),
                training_sources=dict((prior.adapter.TRAIN,prior.SLIDES,prior.CUBE)),training_count=len(rows),
                comparator_sha256=frozen["sha256"],radial_sha256=radial["sha256"],adapted=adapted,
                evaluation_sources=dict((prior.adapter.TEST,DOWEL,FROZEN)),dowel_release_sha256=p["release_sha256"],
                groups=groups,scope="Offline Cartesian command errors. Reused synthetic teacher and fixture groups "
                "withheld from coefficient fitting. The radial control already encodes a scalar displacement gain. "
                "No new IK, tracking, torque or physical success labels.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
