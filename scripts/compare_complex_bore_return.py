"""Compare a local workcell return at fixed source bore axes and pin offsets."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.compare_complex_bore_eccentricity import gap
from scripts.screen_workcell_tilted_bores import profile

SOURCE = "complex-workcell-002.glb"


def load(blob):
    if len(blob)>256*1024*1024:
        raise ValueError("GLB exceeds local size budget")
    return trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False)


def mesh_at(scene,name):
    if name not in scene.graph.nodes_geometry:
        return None
    transform,geom=scene.graph[name]
    mesh=scene.geometry[geom].copy()
    mesh.apply_transform(transform)
    return mesh


def section_values(mesh,center,y):
    if mesh is None:
        return None
    section=profile(mesh,center,y)
    if section is None:
        return None
    _,inner=section
    values=[]
    for offset in (0,18,20):
        for angle in ((0,) if offset==0 else range(0,360,45)):
            theta=np.deg2rad(angle)
            delta=offset*1e-6*np.array([np.cos(theta),np.sin(theta)])
            values.append(gap(inner,delta))
    return values if all(v is not None for v in values) else None


def compare(blob, source_name=SOURCE):
    if source_name not in PINS:
        raise ValueError("Unknown reference")
    original=(ROOT/source_name).read_bytes()
    if hashlib.sha256(original).hexdigest()!=PINS[source_name]:
        raise ValueError("Changed reference")
    source,candidate=load(original),load(blob)
    names=sorted(n for n in source.graph.nodes_geometry if n.startswith("bushing-"))
    if len(names)!=36:
        raise ValueError("Unexpected source roster")
    rows=[]
    for name in names:
        ref=mesh_at(source,name)
        center=ref.bounds.mean(axis=0)
        a=section_values(ref,center[[0,2]],center[1])
        b=section_values(mesh_at(candidate,name),center[[0,2]],center[1])
        if a is None:
            raise ValueError("Invalid reference section")
        if b is None:
            rows.append(dict(node=name,status="unresolved",samples=[]))
            continue
        samples=[]
        labels=[(0,0)]+[(offset,angle) for offset in (18,20) for angle in range(0,360,45)]
        for (offset,angle),before,after in zip(labels,a,b,strict=True):
            samples.append(dict(offset_um=offset,heading_deg=angle,source_um=before,
                                supplied_um=after,delta_um=after-before,
                                fit_decision_changed=(before>0)!=(after>0)))
        rows.append(dict(node=name,status="measured",samples=samples))
    known=[s for r in rows for s in r["samples"]]
    return dict(schema="daedalus.complex_bore_return.v1",source_sha256=PINS[source_name],
                candidate_sha256=hashlib.sha256(blob).hexdigest(),
                unresolved_nodes=[r["node"] for r in rows if r["status"]!="measured"],
                changed_decisions=sum(s["fit_decision_changed"] for s in known),
                maximum_absolute_delta_um=max((abs(s["delta_um"]) for s in known),default=None),
                rows=rows,scope="Fixed source axes and mid-plane rigid-circle margins at "
                    "sampled offsets and headings. Missing or open sections are unresolved. "
                    "No full-depth fit, contact or service provenance is established.")


def controls():
    from scripts.prepare_animated_slide import parse, encode
    source=(ROOT/SOURCE).read_bytes()
    doc,data=parse(source)
    shifted,=[n for n in doc["nodes"] if n.get("name")=="bushing-0-0"]
    shifted["translation"]=[.000005,0.,0.]
    missing,=[n for n in doc["nodes"] if n.get("name")=="bushing-0-1"]
    missing["name"]="unidentified-bushing-control"
    result=compare(encode(doc,data))
    return dict(schema="daedalus.complex_bore_return_control.v1",synthetic=True,
                source_sha256=result["source_sha256"],candidate_sha256=result["candidate_sha256"],
                unresolved_nodes=result["unresolved_nodes"],changed_decisions=result["changed_decisions"],
                maximum_absolute_delta_um=result["maximum_absolute_delta_um"],
                changed_samples=[s for r in result["rows"] if r["node"]=="bushing-0-0"
                                 for s in r["samples"] if s["fit_decision_changed"]],
                scope="Synthetic 5 µm shift and renamed node. No WEB output was measured.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate",type=Path,nargs="?")
    parser.add_argument("--control",action="store_true")
    args=parser.parse_args()
    if args.control == bool(args.candidate):
        parser.error("Provide a candidate or --control")
    print(json.dumps(controls() if args.control else compare(args.candidate.read_bytes()),
                     indent=2,allow_nan=False))
