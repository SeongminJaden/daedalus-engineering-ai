"""Train-only Gaussian kernel ridge regression for synthetic XYZ command deltas."""
import json
import math
import numpy as np
from scipy.spatial.distance import cdist, pdist
from . import embodiment_frame_demo_adapter as adapter

fmt=adapter.fmt
SLIDES=("embodiment-frame-axis-curriculum-v1.json","aa5c5a12177254d02e845dbcdb454e3bc09ed5cb33e639e722aa55a01cf00dea")
CUBE=("embodiment-frame-diagonal-cube-transfer-v1.json","f21757d6b6952107d63ed747631c746aad98e000e154c3280e677ae9bb11c109")
PAN=("embodiment-frame-weigh-pan-v1.json","93c8a7aae455d4f1728fa66e2128b9e8c6f0e917204a59dc79beb671c5d1b800")
DRAIN=("embodiment-frame-drain-collar-transfer-v1.json","674d3b07adb0ca7f805b2ea304edfb3f2567f2439239ebee65c3b215da8dde03")
PLAN=dict(schema="daedalus.gaussian_cartesian_delta.v1",coordinates="base XYZ displacement in meters",
          width_rule="median nonzero pairwise training distance",ridge=1e-6,
          support="maximum training norm",evaluation_gap_m=.004)


def training(root):
    original,teacher=adapter.load(root,adapter.TRAIN,"source_teacher_sha256")
    slides=fmt.read(root,*SLIDES)
    cube=fmt.read(root,*CUBE)
    records=[original,slides["training_rows"],cube["additions"]]
    parent,candidate=slides["model"],cube["model"]
    if (fmt.digest(parent["body"])!=parent["sha256"] or fmt.digest(candidate["body"])!=candidate["sha256"]
            or candidate["body"]["parent"]!=parent["sha256"] or candidate["body"]["teacher"]!=teacher
            or fmt.digest(records[1])!=parent["body"]["extra_training_sha256"]
            or fmt.digest(records[2])!=candidate["body"]["cube_lessons_sha256"]):
        raise ValueError("Training provenance mismatch")
    rows=sum(records,[])
    if len(rows)!=32 or len({fmt.digest(r) for r in rows})!=32:
        raise ValueError("Unexpected training roster")
    return rows,[fmt.digest(r) for r in records],candidate


def fit(rows,group_hashes):
    x=np.asarray([adapter.vec(row["delta_m"]) for row in rows])
    y=np.asarray([adapter.vec(row["label_m"]) for row in rows])
    if len(x)<4 or np.linalg.matrix_rank(x)<3 or len(np.unique(x,axis=0))!=len(x):
        raise ValueError("Degenerate training observations")
    width=float(np.median(pdist(x)))
    kernel=np.exp(-cdist(x,x,"sqeuclidean")/(2*width**2))
    weights=np.linalg.solve(kernel+PLAN["ridge"]*np.eye(len(x)),y)
    body=dict(plan=PLAN,train_sha256=fmt.digest(rows),training_group_hashes=group_hashes,
              centers_m=x.tolist(),weights_m=weights.round(13).tolist(),width_m=width,
              radius_m=float(np.linalg.norm(x,axis=1).max()))
    return dict(body=body,sha256=fmt.digest(body))


def predict(model,delta):
    b=model["body"]
    if fmt.digest(b)!=model["sha256"]:
        raise ValueError("Changed model seal")
    query=adapter.vec(delta)
    if np.linalg.norm(query)>b["radius_m"]+1e-12:
        return None
    squares=np.sum((np.asarray(b["centers_m"])-query)**2,axis=1)
    return (np.exp(-squares/(2*b["width_m"]**2)) @ np.asarray(b["weights_m"])).tolist()


def score(model,base,train,raw):
    tool=adapter.vec(raw["tool_m"])
    goal=adapter.vec(raw["goal_m"])
    delta=goal-tool
    gaps={k:min(math.dist(v,r[k]) for r in train) for k,v in (("goal_m",goal),("delta_m",delta))}
    eligible=min(gaps.values())>=PLAN["evaluation_gap_m"]
    actions=dict(hull=None,radial=None,regression=None)
    if eligible:
        frame=adapter.TEST_FRAME
        rot,off=adapter.frame(frame)
        issued=adapter.predict(base,1000*(rot.T@(tool-off)),1000*(rot.T@(goal-off)),frame)
        actions.update({k:(np.asarray(a)-tool).tolist() if a is not None else None for k,a in issued.items()})
        actions["regression"]=predict(model,delta)
    target=raw["label_m"]
    return dict(request_sha256=fmt.digest([raw["tool_m"],raw["goal_m"]]),eligible=eligible,gaps_m=gaps,
                reference_delta_m=target,command_delta_m=actions,errors_m={
                    k:math.dist(v,target) if v is not None else None for k,v in actions.items()},physical_outcome=None)


def summarize(rows):
    out={}
    for k in ("hull","radial","regression"):
        errors=[r["errors_m"][k] for r in rows if r["errors_m"][k] is not None]
        out[k]=dict(total=len(rows),excluded=sum(not r["eligible"] for r in rows),issued=len(errors),
                    abstained=sum(r["eligible"] and r["errors_m"][k] is None for r in rows),
                    mean_issued_error_m=sum(errors)/len(errors) if errors else None,max_issued_error_m=max(errors,default=None))
    return out


def report(root=fmt.ROOT):
    rows,hashes,base=training(root)
    model=fit(rows,hashes)
    # Evaluation opens only after the learned weights and support radius have a digest.
    lessons,teacher=adapter.load(root,adapter.TEST,"teacher_sha256")
    if teacher!=base["body"]["teacher"]:
        raise ValueError("Unmatched teacher")
    groups={"cap_curriculum":("archived teacher label",lessons)}
    for name,source in (("weigh_pan",PAN),("drain_collar",DRAIN)):
        d=fmt.read(root,*source)
        g=d["registration"]
        goal=g["geometry"]["goal_m"] if "geometry" in g else g["goal_m"]
        tool=d["tool_m"]
        # Synthetic geometric reference, never a measured actuator or physical outcome.
        groups[name]=("desired Cartesian displacement",[
            dict(goal_m=goal,tool_m=tool,label_m=np.subtract(goal,tool).tolist())])
    evaluated={}
    for name,(label,items) in groups.items():
        scores=[score(model,base,rows,item) for item in items]
        evaluated[name]=dict(reference=label,rows=scores,summary=summarize(scores))
    return dict(schema="daedalus.frozen_cartesian_regression_benchmark.v1",training_sources=dict((adapter.TRAIN,SLIDES,CUBE)),
                evaluation_sources=dict((adapter.TEST,PAN,DRAIN)),frozen_baseline_sha256=base["sha256"],model=model,
                training_count=len(rows),groups=evaluated,
                scope="Weights fitted only to 32 synthetic teacher-labelled translations. Same radius for regression and "
                      "radial control; hull reports its narrower support. Previously studied evaluation groups withheld "
                      "from this fit. No evaluation-based hyperparameter choice, task execution, or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
