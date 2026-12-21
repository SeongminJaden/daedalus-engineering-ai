"""Measure target ambiguity when an overhead label pass uses mesh IDs."""
from collections import defaultdict
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_instances import ROOT, load
from scripts.workcell_label_transfer import sites, sample

PARENT = "d0de87083d5a6c12f2a4f59db62319a699796e38a62427a4080c484fc204993a"


def score(points, labels):
    groups = defaultdict(list)
    for (name,x,z),label in zip(points,labels,strict=True):
        groups[label].append((name,x,z))
    ambiguous = []
    errors = []
    for label,rows in sorted(groups.items()):
        coords = np.array([row[1:] for row in rows])*1000
        mean = coords.mean(axis=0)
        errors.extend(np.linalg.norm(coords-mean,axis=1))
        if len(rows)>1:
            ambiguous.append(dict(label=label,sites=[row[0] for row in rows],
                                  mean_xz_mm=mean.tolist()))
    return dict(distinct_labels=len(groups),best_correct_sites=len(groups),
                ambiguous_sites=sum(len(g["sites"]) for g in ambiguous),
                rms_mm=float(np.sqrt(np.mean(np.square(errors)))),max_mm=float(max(errors)),
                groups=ambiguous)


def study():
    raw = (ROOT/"workcell-reuse-001.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Changed shared scene manifest")
    manifest = json.loads(raw)
    points = list(sites())
    names = [q[0] for q in points]
    cases = {}
    for key,file,digest in (("flat","complex-workcell-001.glb","source_sha256"),
                            ("shared","workcell-reuse-001.glb","sha256")):
        blob = (ROOT/file).read_bytes()
        if sha256(blob).hexdigest()!=manifest[digest]:
            raise ValueError("Changed workcell")
        scene = load(blob)
        depth,owners = sample(scene,points=points)
        if not np.isfinite(depth).all() or not np.all(owners==np.array(names)[:,None]):
            raise ValueError("Unexpected patch occlusion")
        meshes = [scene.graph[name][1] for name in names]
        cases[key] = dict(rays=int(depth.size),node=score(points,names),mesh=score(points,meshes))
    return dict(schema="daedalus.instance_labels.v1",parent_sha256=PARENT,sites=len(names),cases=cases,
                scope="Offline first-hit labels. Equal prior over authored patch centers. "
                "One prediction per ID without pixel coordinates, depth or tracking. "
                "Mean XZ minimizes squared target error. No service inference.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
