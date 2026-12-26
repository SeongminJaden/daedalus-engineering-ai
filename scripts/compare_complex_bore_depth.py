"""Compare sampled bore margins along the depth of the 002 workcell."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.compare_complex_bore_return import SOURCE, load, mesh_at, section_values

FRACTIONS=(.1,.3,.5,.7,.9)


def compare(blob):
    raw=(ROOT/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[SOURCE]:
        raise ValueError("Changed source")
    source,candidate=load(raw),load(blob)
    names=sorted(n for n in source.graph.nodes_geometry if n.startswith("bushing-"))
    if len(names)!=36:
        raise ValueError("Unexpected source roster")
    planes=[]
    for name in names:
        ref=mesh_at(source,name)
        supplied=mesh_at(candidate,name)
        low,high=ref.bounds
        center=ref.bounds.mean(axis=0)[[0,2]]
        for fraction in FRACTIONS:
            y=float(low[1]+fraction*(high[1]-low[1]))
            a=section_values(ref,center,y)
            b=section_values(supplied,center,y)
            if a is None:
                raise ValueError("Invalid source section")
            if b is None:
                planes.append(dict(node=name,fraction=fraction,status="unresolved"))
                continue
            planes.append(dict(node=name,fraction=fraction,status="measured",
                source_min_um=min(a),supplied_min_um=min(b),
                maximum_absolute_delta_um=max(abs(x-z) for x,z in zip(a,b,strict=True)),
                changed_decisions=sum((x>0)!=(z>0) for x,z in zip(a,b,strict=True))))
    return dict(schema="daedalus.complex_bore_depth_return.v1",
                source_sha256=PINS[SOURCE],candidate_sha256=hashlib.sha256(blob).hexdigest(),
                fractions=FRACTIONS,offsets_um=[0,18,20],headings_deg=list(range(0,360,45)),
                unresolved_planes=sum(p["status"]!="measured" for p in planes),
                changed_decisions=sum(p.get("changed_decisions",0) for p in planes),planes=planes,
                scope="Five source-height planes and fixed-axis circular pins. Between-plane "
                      "clearance, tilt, contact and service provenance remain unverified.")


def taper_control():
    from scripts.prepare_animated_slide import parse, encode
    raw=(ROOT/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[SOURCE]:
        raise ValueError("Changed source")
    doc,binary=parse(raw)
    node,=[n for n in doc["nodes"] if n.get("name")=="bushing-0-0"]
    if any(k in node for k in ("translation","rotation","scale","matrix","children")):
        raise ValueError("Unexpected control transform")
    if sum(n.get("mesh")==node["mesh"] for n in doc["nodes"])!=1:
        raise ValueError("Control mesh is shared")
    primitive,=doc["meshes"][node["mesh"]]["primitives"]
    acc=doc["accessors"][primitive["attributes"]["POSITION"]]
    view=doc["bufferViews"][acc["bufferView"]]
    if (acc["componentType"]!=5126 or acc["type"]!="VEC3" or view["buffer"]!=0
            or view.get("byteStride",12)!=12 or acc.get("byteOffset",0)!=0):
        raise ValueError("Unexpected position layout")
    data=bytearray(binary)
    vertices=np.frombuffer(data,dtype="<f4",count=acc["count"]*3,
                           offset=view.get("byteOffset",0)).reshape(-1,3)
    center=(vertices.min(axis=0)+vertices.max(axis=0))/2
    radial=vertices[:,[0,2]]-center[[0,2]]
    radii=np.linalg.norm(radial,axis=1)
    inner=(radii>.0098)&(radii<.0102)
    # Opposite radial changes at the ends preserve the mid-plane to roundoff.
    half=(vertices[:,1].max()-vertices[:,1].min())/2
    delta=-5e-6*(vertices[:,1]-center[1])/half
    vertices[np.ix_(inner,[0,2])]+=radial[inner]*(delta[inner]/radii[inner])[:,None]
    acc["min"],acc["max"]=vertices.min(axis=0).tolist(),vertices.max(axis=0).tolist()
    return encode(doc,bytes(data))


def control():
    result=compare(taper_control())
    target=[p for p in result["planes"] if p["node"]=="bushing-0-0"]
    return dict(schema="daedalus.complex_bore_depth_control.v1",synthetic=True,
                source_sha256=result["source_sha256"],candidate_sha256=result["candidate_sha256"],
                unresolved_planes=result["unresolved_planes"],changed_decisions=result["changed_decisions"],
                target_planes=target,scope="Synthetic linear inner-wall taper. No WEB result.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate",type=Path,nargs="?")
    p.add_argument("--control",action="store_true")
    args=p.parse_args()
    if args.control==bool(args.candidate):
        p.error("Provide a candidate or --control")
    print(json.dumps(control() if args.control else compare(args.candidate.read_bytes()),indent=2,allow_nan=False))
