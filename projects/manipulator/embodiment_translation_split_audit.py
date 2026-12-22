"""Audit translated copies of ordered Cartesian paths across the synthetic clone splits."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from . import embodiment_cartesian_arch_origins as arch
from . import embodiment_heldout_policy_retarget as heldout

family=arch.family
ARCH=("embodiment-cartesian-arch-origins-v1.json",
      "00307296be9b45286b4e9e7159922f78319ff809d518abaec59798504fb77f2e")


def shape_key(points):
    if not isinstance(points,list) or len(points)<2:
        raise ValueError("Expected at least two ordered Cartesian knots")
    coords=[]
    for p in points:
        if not isinstance(p,list) or len(p)!=3 or any(type(n) not in (int,float) for n in p):
            raise ValueError("Expected three numeric base-frame metre coordinates")
        coords.append([Fraction(str(n)) for n in p])
    # Exact arithmetic on the decoded decimal values; no distance tolerance or grid rounding.
    return family.digest([[str(x-y) for x,y in zip(row,coords[0],strict=True)] for row in coords])


def audit(tasks):
    shapes={}
    for t in tasks:
        if t["split"] not in ("train","development","held_out") or t["task_id"]!=family.digest([t["family"],t["xyz_m"]]):
            raise ValueError("Invalid split or source task identity")
        key=shape_key(t["xyz_m"])
        group=shapes.setdefault(key,dict(split=t["split"],placements={}))
        if group["split"]!=t["split"]:
            raise ValueError(f"Translation-equivalent path spans {group['split']} and {t['split']}: {key}")
        absolute=family.digest(t["xyz_m"])
        group["placements"].setdefault(absolute,[]).append(t["task_id"])
    return dict(record_count=len(tasks),distinct_placements=sum(len(g["placements"]) for g in shapes.values()),
                distinct_shapes=len(shapes),groups=shapes)


def study():
    bc=family.bc
    load=family.base.retime.policy.segments.load
    if sha256(Path(bc.__file__).read_bytes()).hexdigest()!=family.GENERATOR_SHA:
        raise ValueError("Changed synthetic generator")
    train=load(bc.TRAIN,heldout.TRAIN_FILE)
    checkpoint=load(*family.CHECKPOINT)
    extra=load(*ARCH)
    bc.verify(train)
    bc.verify(checkpoint)
    if train["content_sha256"]!=checkpoint["train_sha256"] or extra["checkpoint_sha256"]!=checkpoint["content_sha256"]:
        raise ValueError("Checkpoint lineage differs")
    tasks=[ep["task"] for ep in train["episodes"]]
    if tasks!=list(bc.tasks("train")):
        raise ValueError("Training records differ from registered split")
    tasks+=list(bc.tasks("development"))+list(bc.tasks("held_out"))
    tasks.extend(dict(family=r["task"],split=r["split"],task_id=r["task_id"],xyz_m=r["target_base_m"])
                 for r in extra["references"])
    return dict(schema="daedalus.translation_split_audit.v1",generator_sha256=family.GENERATOR_SHA,
                sources=dict([(bc.TRAIN,heldout.TRAIN_FILE),family.CHECKPOINT,ARCH]),
                checkpoint_sha256=checkpoint["content_sha256"],**audit(tasks),
                scope="Ordered arm-base XYZ positions in metres. Exact translations only; rotated, scaled, reversed, "
                      "resampled or approximately matching paths require separate review. No statistical independence claim.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True))
