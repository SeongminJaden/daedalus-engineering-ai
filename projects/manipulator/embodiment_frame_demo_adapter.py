"""Frame-tagged synthetic demonstration ingestion and curriculum-held-out command scoring."""
import json
import math
import numpy as np
from scipy.spatial import ConvexHull
from . import embodiment_stratified_episode_export as fmt

TRAIN=("embodiment-terminal-block-icosahedron-v1.json","71cf9424da4b1c3a5e2fb788ef7c1af694528f4b349080262d6f8f9ca6765f72")
TEST=("embodiment-cap-plunger-curriculum-v1.json","caa63c9eca17fb06b9a3f25fcf5ce305f64eb312cfdfba0dc5abb30015574b62")
TRAIN_FRAME=dict(name="training_jig",rotation=[[0,0,1],[1,0,0],[0,1,0]],translation_m=[.2,-.1,.05])
TEST_FRAME=dict(name="evaluation_jig",rotation=[[0,-1,0],[1,0,0],[0,0,1]],translation_m=[.4,-.1,.2])


def frame(spec):
    r=np.asarray(spec["rotation"],dtype=float)
    t=np.asarray(spec["translation_m"],dtype=float)
    if (r.shape!=(3,3) or t.shape!=(3,) or not np.isfinite(t).all() or
            not np.allclose(r.T@r,np.eye(3),atol=1e-10,rtol=0) or not math.isclose(np.linalg.det(r),1,abs_tol=1e-10)):
        raise ValueError("Expected finite right-handed rigid transform")
    return r,t


def vec(x):
    v=np.asarray(x,dtype=float)
    if v.shape!=(3,) or not np.isfinite(v).all():
        raise ValueError("Expected finite XYZ")
    return v


def encode_record(raw, spec):
    r,t=frame(spec)
    return dict(frame_sha256=fmt.digest(spec), length_unit="mm",
                tool=(1000*(r.T@(vec(raw["tool_m"])-t))).tolist(),
                goal=(1000*(r.T@(vec(raw["goal_m"])-t))).tolist(),
                command_delta=(1000*(r.T@vec(raw["label_m"]))).tolist())


def decode(record,spec):
    if record["frame_sha256"]!=fmt.digest(spec) or record["length_unit"]!="mm":
        raise ValueError("Frame or units mismatch")
    r,t=frame(spec)
    return (r@(vec(record["tool"])/1000)+t, r@(vec(record["goal"])/1000)+t,
            r@(vec(record["command_delta"])/1000))


def load(root,ref,teacher_key):
    doc=fmt.read(root,*ref)
    model=doc["model"]
    body=model["body"]
    if (fmt.digest(body)!=model["sha256"] or body["plan"]["split"]!="synthetic_train"
            or fmt.digest(doc["training"])!=body["training_sha256"]):
        raise ValueError("Lesson archive not authenticated")
    return doc["training"],body[teacher_key]


def fit(rows,teacher):
    canonical=[decode(r,TRAIN_FRAME) for r in rows]
    x=np.asarray([g-t for t,g,_ in canonical])
    y=np.asarray([v for _,_,v in canonical])
    gain=float(np.sum(x*y)/np.sum(x*x))
    if np.linalg.matrix_rank(x)!=3 or not np.allclose(x*gain,y,atol=1e-12,rtol=0):
        raise ValueError("Teaching observations do not support this model")
    body=dict(schema="daedalus.frame_aware_radial_command.v1",gain=gain,train_sha256=fmt.digest(rows),teacher=teacher,
              radius_m=float(np.linalg.norm(x,axis=1).max()),facets=ConvexHull(x).equations.tolist(),source=dict([TRAIN]))
    return dict(body=body,sha256=fmt.digest(body))


def predict(model,tool,goal,spec):
    if model["sha256"]!=fmt.digest(model["body"]):
        raise ValueError("Changed policy seal")
    b=model["body"]
    r,t=frame(spec)
    start=r@(vec(tool)/1000)+t
    delta=r@((vec(goal)-vec(tool))/1000)
    planes=np.asarray(b["facets"])
    command=(start+b["gain"]*delta).tolist()
    return dict(hull=command if np.max(planes[:,:3]@delta+planes[:,3])<=1e-12 else None,
                radial=command if np.linalg.norm(delta)<=b["radius_m"]+1e-12 else None)


def report(root=fmt.ROOT):
    training,teacher=load(root,TRAIN,"source_teacher_sha256")
    records=[encode_record(r,TRAIN_FRAME) for r in training]
    model=fit(records,teacher)
    heldout,other=load(root,TEST,"teacher_sha256")
    if teacher!=other:
        raise ValueError("Different evaluation teacher")
    results=[]
    for raw in heldout:
        delta_gap=min(math.dist(raw["delta_m"],r["delta_m"]) for r in training)
        goal_gap=min(math.dist(raw["goal_m"],r["goal_m"]) for r in training)
        if min(delta_gap,goal_gap)<.004:
            raise ValueError("Overlapping curricula")
        sample=encode_record(raw,TEST_FRAME)
        commands=predict(model,sample["tool"],sample["goal"],TEST_FRAME)
        expected=vec(raw["tool_m"])+vec(raw["label_m"])
        # A frame-blind interface still knows the base tool position and the units.
        blind=vec(raw["tool_m"])+model["body"]["gain"]*(vec(sample["goal"])-vec(sample["tool"]))/1000
        results.append(dict(lesson_sha256=fmt.digest(raw),goal_gap_m=goal_gap,delta_gap_m=delta_gap,
            errors_m={k:math.dist(v,expected) if v is not None else None for k,v in commands.items()},
            frame_blind_error_m=math.dist(blind,expected),physical_outcome=None))
    return dict(schema="daedalus.frame_demo_transfer.v1",sources=dict((TRAIN,TEST)),model=model,
                train_frame=TRAIN_FRAME,evaluation_frame=TEST_FRAME,training_count=len(records),evaluation=results,
                coverage={k:sum(r["errors_m"][k] is not None for r in results) for k in ("hull","radial")},
                scope="Synthetic re-encoding in declared calibrated frames. The second archived curriculum was withheld "
                "from this fit but used in earlier studies. Shared teacher, equal radius, distinct displacement directions. "
                "Isotropic response is a modeling assumption; task execution, support on hardware and frame calibration are unassessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
