"""Detect exact proper-rigid and time-reversed Cartesian paths across synthetic splits."""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path

from . import embodiment_translation_split_audit as prior


def oriented_signature(points):
    # Ordered pair distances determine the path up to an orthogonal transformation.
    distances = tuple(sum((x-y)**2 for x,y in zip(a,b)) for a,b in combinations(points,2))
    vectors = [tuple(x-y for x,y in zip(p,points[0])) for p in points[1:]]
    # In rank 3 the first nonzero oriented volume distinguishes the two handednesses.
    # In lower rank a reflection on the span can extend to a proper rotation in 3-D.
    orientation = 0
    for a,b,c in combinations(vectors,3):
        volume = (a[0]*(b[1]*c[2]-b[2]*c[1]) - a[1]*(b[0]*c[2]-b[2]*c[0])
                  + a[2]*(b[0]*c[1]-b[1]*c[0]))
        if volume:
            orientation = 1 if volume>0 else -1
            break
    return distances,orientation


def fingerprint(points):
    if not isinstance(points,list) or len(points)<2:
        raise ValueError("Expected at least two ordered knots")
    coords=[]
    for p in points:
        if (not isinstance(p,list) or len(p)!=3 or
                any(type(x) not in (int,float) or (type(x) is float and not math.isfinite(x)) for x in p)):
            raise ValueError("Expected three finite XYZ coordinates")
        coords.append(tuple(Fraction(str(x)) for x in p))
    distances,orientation=min(oriented_signature(coords),oriented_signature(coords[::-1]))
    return prior.family.digest([len(coords),[str(d) for d in distances],orientation])


def audit(tasks):
    groups={}
    for t in tasks:
        family,split,points=t["family"],t["split"],t["xyz_m"]
        if split not in ("train","development","held_out") or t["task_id"]!=prior.family.digest([family,points]):
            raise ValueError("Invalid split or source task identity")
        groups.setdefault(fingerprint(points),[]).append(dict(family=family,split=split,task_id=t["task_id"],
                placement_sha256=prior.family.digest(points),xyz_m=points))
    collisions=[k for k,rows in groups.items() if len({r["split"] for r in rows})>1]
    return dict(record_count=len(tasks),distinct_placements=len({r["placement_sha256"] for g in groups.values() for r in g}),
                distinct_shapes=len(groups),groups=groups,cross_split_shape_ids=sorted(collisions),passes=not collisions)


def study():
    bc=prior.family.bc
    load=prior.family.base.retime.policy.segments.load
    if sha256(Path(bc.__file__).read_bytes()).hexdigest()!=prior.family.GENERATOR_SHA:
        raise ValueError("Changed generator")
    train=load(bc.TRAIN,prior.heldout.TRAIN_FILE)
    cp=load(*prior.family.CHECKPOINT)
    extra=load(*prior.ARCH)
    bc.verify(train)
    bc.verify(cp)
    tasks=[e["task"] for e in train["episodes"]]
    if (tasks!=list(bc.tasks("train")) or cp["train_sha256"]!=train["content_sha256"]
            or cp["content_sha256"]!=extra["checkpoint_sha256"]):
        raise ValueError("Invalid training/checkpoint lineage")
    tasks+=list(bc.tasks("development"))+list(bc.tasks("held_out"))
    tasks.extend(dict(family=r["task"],split=r["split"],task_id=r["task_id"],xyz_m=r["target_base_m"])
                 for r in extra["references"])
    return dict(schema="daedalus.rigid_split_audit.v1",generator_sha256=prior.family.GENERATOR_SHA,
                checkpoint_sha256=cp["content_sha256"],sources=dict([(bc.TRAIN,prior.heldout.TRAIN_FILE),prior.family.CHECKPOINT,prior.ARCH]),
                **audit(tasks),scope="Exact arithmetic on decoded Cartesian metre values. Allows translation, proper rotation "
                "and reversal. No scaling, resampling, general reordering or approximate matching.")


if __name__=="__main__":
    result=study()
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    raise SystemExit(0 if result["passes"] else 1)
