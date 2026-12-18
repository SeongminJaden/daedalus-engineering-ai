"""Evaluate one versioned synthetic Cartesian demonstration as independent static sites."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from .arm import build_arm
from .embodiment_cartesian import SEED
from .embodiment_ik import solve_position
from .embodiment_pilot import _digest
from .startup_torque import _changed_forearm_length


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate demonstration field")
    return fields


def _finite(value):
    return type(value) in (int,float) and math.isfinite(value)


def load_demo(path,expected_split=None):
    raw = Path(path).read_bytes()
    doc = json.loads(raw,object_pairs_hook=_unique_fields)
    if not isinstance(doc,dict) or set(doc)!={"schema","demo_id","frame","units","split","provenance",
                                                  "permitted_use","samples","content_sha256"}:
        raise ValueError("Invalid demonstration fields")
    digest = doc["content_sha256"]
    if digest!=_digest({k:v for k,v in doc.items() if k!="content_sha256"}):
        raise ValueError("Demonstration content digest mismatch")
    if (doc["schema"]!="daedalus.synthetic_cartesian_demo.v1" or doc["frame"]!="arm_base"
            or doc["units"]!={"position":"m","time":"s"}):
        raise ValueError("Unsupported schema, coordinate frame or units")
    if doc["split"] not in ("development","held_out","negative_control") or (
            expected_split is not None and expected_split!=doc["split"]):
        raise ValueError("Invalid or unexpected whole-demonstration split")
    provenance = doc["provenance"]
    if (not isinstance(provenance,dict) or set(provenance)!={"kind","creator","method"}
            or provenance["kind"]!="synthetic" or not all(isinstance(v,str) and v.strip() for v in provenance.values())
            or not isinstance(doc["demo_id"],str) or not doc["demo_id"].strip()):
        raise ValueError("Missing synthetic demonstration identity or provenance")
    uses = doc["permitted_use"]
    if (not isinstance(uses,list) or not all(isinstance(v,str) and v.strip() for v in uses)
            or "static_evaluation" not in uses):
        raise ValueError("Static evaluation requires declared permitted use")
    frames = doc["samples"]
    if not isinstance(frames,list) or not 1<=len(frames)<=1000:
        raise ValueError("Supply 1 to 1000 timestamped samples")
    previous = -1.
    for sample in frames:
        if not isinstance(sample,dict) or set(sample)!={"t","xyz"}:
            raise ValueError("Invalid sample fields")
        t,xyz = sample["t"],sample["xyz"]
        if not _finite(t) or t<0 or t<=previous:
            raise ValueError("Times must be nonnegative, finite and strictly increasing")
        if not isinstance(xyz,list) or len(xyz)!=3 or not all(_finite(v) for v in xyz):
            raise ValueError("Each position requires three finite coordinates")
        previous = t
    return doc,hashlib.sha256(raw).hexdigest()


def demo_rows(path,expected_split=None):
    doc,source = load_demo(path,expected_split)
    arm = build_arm()
    group = _digest([doc["frame"],doc["units"],doc["samples"]])
    designs = []
    for change in (-.02,0.,.02):
        design = _changed_forearm_length(arm,change)
        designs.append((change,design,_digest(design.model_dump(mode="json"))))
    for i,sample in enumerate(doc["samples"]):
        pair = _digest([group,i])
        for change,design,design_id in designs:
            yield dict(schema="daedalus.embodiment_demo_evaluation.v1",demo_id=doc["demo_id"],
                       split=doc["split"],source_sha256=source,content_sha256=doc["content_sha256"],
                       trajectory_group_id=group,pair_id=pair,row_id=_digest(["demo_eval.v1",doc["content_sha256"],design_id,i]),
                       provenance=doc["provenance"],permitted_use=doc["permitted_use"],frame=doc["frame"],sample=i,
                       time_s=sample["t"],target_m=sample["xyz"],initial_q_rad=SEED,forearm_change_m=change,
                       design_sha256=design_id,joint_names=[j.name for j in design.actuated_joints()],
                       assumed_density_kg_m3=2700.,payload_kg=0.,
                       **solve_position(design,sample["xyz"],SEED,.005,[10.]*6,100,2700.))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    args = parser.parse_args()
    try:
        for row in demo_rows(args.input,args.expect_split):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except (ValueError,OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
