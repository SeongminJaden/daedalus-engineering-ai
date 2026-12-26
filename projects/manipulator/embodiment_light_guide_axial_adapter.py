"""Finite axial symmetry augmentation of a synthetic translation teacher; offline entry diagnostic."""
import itertools
import math

import numpy as np
from scipy.spatial import ConvexHull

from . import embodiment_light_guide_preflight as fixture

io=fixture.caller.boundary.dataset
TRAIN=("embodiment-cube-datum-adapter-v1.json","723f148c0416b0221ce3c7ea4c5423128bbeb717e1aa0eb312b287beb799bca4")
EVALUATION=("embodiment-light-guide-preflight-v1.json","1902413e32a8b80afd874d247604c0abbe03b2ebb1dedf5f348a7185691eb2d7")
TOL=1e-12


def fit(rows,parent):
    x=np.array([r["delta_m"] for r in rows])
    y=np.array([r["label_m"] for r in rows])
    origin=np.array(rows[0]["tool_xyz"])
    if (parent["split"]!="synthetic_train" or io.digest(rows)!=parent["training_sha256"]
        or x.shape!=(8,3) or y.shape!=(8,3) or not np.isfinite([x,y]).all()
        or any(not np.array_equal(r["tool_xyz"],origin) or not np.allclose(origin+r["delta_m"],r["goal_m"],atol=TOL,rtol=0) for r in rows)):
        raise ValueError("Changed training content or split")
    h=float(np.max(np.abs(x)))
    if h<=0 or set(map(tuple,x))!=set(itertools.product((-h,h),repeat=3)):
        raise ValueError("Expected eight complete symmetric corners")
    # Hold out each signed corner before deriving any extra label.
    for j in range(8):
        xx,yy=np.delete(x,j,axis=0),np.delete(y,j,axis=0)
        gain=float(np.sum(xx*yy)/np.sum(xx*xx))
        if not np.allclose(gain*x[j],y[j],rtol=0,atol=TOL):
            raise ValueError("Training labels do not support scalar rotation equivariance")
    radius=float(np.linalg.norm(x[0]))
    point=np.vstack([np.eye(3),-np.eye(3)])*radius
    # Proper rotations taking the first corner to each signed axis also act on its action.
    from scipy.spatial.transform import Rotation
    transformed=[]
    for p in point:
        rotation,_=Rotation.align_vectors(p.reshape(1,3),x[:1])
        transformed.append(rotation.apply(y[0]))
    all_x=np.vstack([x,point])
    all_y=np.vstack([y,transformed])
    matrix,_,rank,_=np.linalg.lstsq(all_x,all_y,rcond=None)
    if rank!=3 or not np.allclose(all_x@matrix,all_y,atol=TOL,rtol=0):
        raise ValueError("Augmented labels are inconsistent")
    added=[dict(delta_m=p.tolist(),label_m=l.tolist(),tool_xyz=origin.tolist(),goal_m=(origin+p).tolist())
           for p,l in zip(point,transformed,strict=True)]
    body=dict(schema="daedalus.axial_cube_equivalents.v1",split="synthetic_train",parent_sha256=io.digest(parent),
              train_file_sha256=TRAIN[1],parent_rows_sha256=parent["training_sha256"],teacher_sha256=parent["teacher_sha256"],
              synthetic_equivalents=added,matrix=matrix.tolist(),facets=ConvexHull(all_x).equations.tolist(),
              radius_m=radius,validation="leave-one-original-corner-out scalar-equivariance",boundary_guard_m=TOL)
    return dict(body=body,sha256=io.digest(body))


def query(model, original, tool, goal, minimum_spacing):
    body=model["body"]
    if io.digest(body)!=model["sha256"]:
        raise ValueError("Changed trained adapter")
    if original["command_m"] is not None:
        return original
    delta=np.subtract(goal,tool)
    rows=body["synthetic_equivalents"]
    spacing=dict(goal_m=min(math.dist(goal,r["goal_m"]) for r in rows),
                 delta_m=min(math.dist(delta,r["delta_m"]) for r in rows))
    facets=np.asarray(body["facets"])
    margin=float(max(facets[:,:3]@delta+facets[:,3]))
    status="excluded_spacing" if min(spacing.values())<minimum_spacing else (
            "abstained" if margin>body["boundary_guard_m"] else "issued")
    command=(tool+delta@np.asarray(body["matrix"])).tolist() if status=="issued" else None
    return dict(status=status,command_m=command,branch="axial_symmetry" if command else None,
                margin_m=margin,added_training_separation_m=spacing)


def audit():
    train=io.pinned(TRAIN)
    model=fit(train["train_rows"],train["model"])
    evaluation=io.pinned(EVALUATION)
    if (evaluation["identity"]["policy_sha256"]!=model["body"]["parent_sha256"] or
        evaluation["entry"]["status"]!="abstained" or evaluation["entry"]["decision"]["command_m"] is not None
        or evaluation["nearest_entry_cube_training_delta_m"]<train["spacing_limit_m"]):
        raise ValueError("Incompatible preflight or changed original training exclusion")
    goal=np.array(evaluation["protocol"]["goals_mm"][0])/1000
    tool=np.array(evaluation["tool_start_m"])
    original=evaluation["entry"]["decision"]
    facets=np.asarray(train["model"]["facets"])
    distances=facets[:,:3]@(goal-tool)+facets[:,3]
    i=int(np.argmax(distances))
    if abs(distances[i]-original["margin_m"])>TOL:
        raise ValueError("Original face-margin witness differs")
    result=query(model,original,tool,goal,train["spacing_limit_m"])
    return dict(schema="daedalus.light_guide_axial_adapter.v1",sources=dict([TRAIN,EVALUATION]),model=model,
                candidate=evaluation["candidate"],release_sha256=evaluation["identity"]["start_sha256"],
                fixture_seal=evaluation["prequery_seal_sha256"],goal_m=goal.tolist(),delta_m=(goal-tool).tolist(),
                limiting_original_face=facets[i].tolist(),original=original,adapted=result,
                command_error_m=math.dist(result["command_m"],goal) if result["command_m"] else None,
                ik=None,physical=None,witness_command=None,
                scope="Exploratory support adaptation after the light-guide abstention; only authenticated training labels "
                      "and their synthetic rotations used in fit. Command-only evaluation; no new achieved handoff.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
