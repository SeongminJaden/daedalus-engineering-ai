"""Compare spatially registered spool texture cues on a supplied GLB."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES
from scripts.prepare_animated_slide import parse
from scripts.prepare_web_textured_bank import accessor
from scripts.prepare_label_roll_texture_motion import SPOOL, build, shifted_control
from scripts.prepare_workcell_label_roll import CENTER, sha

SURFACE_TOL_M = 1e-6


def binding(blob):
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == SPOOL]
    index = doc["nodes"].index(node)
    if (index not in doc["scenes"][doc.get("scene",0)]["nodes"] or
            any(k in node for k in ("matrix","translation","rotation","scale","children"))):
        raise ValueError("Expected identity scene-root spool")
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    attrs = prim["attributes"]
    pos = accessor(doc,data,attrs["POSITION"],5126,"VEC3",3,"<f4")
    uv = accessor(doc,data,attrs["TEXCOORD_0"],5126,"VEC2",2,"<f4")
    index_type = doc["accessors"][prim["indices"]]["componentType"]
    faces = accessor(doc,data,prim["indices"],index_type,"SCALAR",1,{5123:"<u2",5125:"<u4"}[index_type]).reshape(-1,3)
    if len(pos)!=len(uv) or not len(faces) or faces.max()>=len(pos) or not np.isfinite(uv).all():
        raise ValueError("Invalid spool attributes")
    info = doc["materials"][prim["material"]]["pbrMetallicRoughness"]["baseColorTexture"]
    if info.get("texCoord",0)!=0 or info.get("extensions"):
        raise ValueError("Unsupported texture transform")
    texture = doc["textures"][info["index"]]
    sampler = doc["samplers"][texture["sampler"]]
    if sampler.get("wrapS",10497)!=10497 or sampler.get("wrapT",10497)!=33071:
        raise ValueError("Unsupported texture wrapping")
    image = doc["images"][texture["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset",0)
    with Image.open(io.BytesIO(data[start:start+view["byteLength"]])) as im:
        pixels = np.asarray(im.convert("RGB")).copy()
    return pos[faces], uv[faces], pixels


def sample(uv, image):
    h,w = image.shape[:2]
    x = (np.floor(np.mod(uv[:,0],1)*w).astype(int))%w
    y = np.minimum(np.floor(np.clip(uv[:,1],0,1)*h).astype(int),h-1)
    return image[y,x].astype(int)


def compare(candidate):
    if len(candidate)>MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source = build()
    result = dict(schema="daedalus.label_roll_texture_review.v1",source_sha256=sha(source),
                  candidate_sha256=sha(candidate),surface_tolerance_m=SURFACE_TOL_M,
                  service_provenance_verified=False,
                  scope="Nearest-texel RGB on registered static spool flank points. Root motion, lighting, "
                        "mipmaps, rendered detection and physical performance are unverified.")
    try:
        a, au, ai = binding(source)
        b, bu, bi = binding(candidate)
        centers = a.mean(axis=1)
        radius = np.linalg.norm(centers[:,[0,2]]-CENTER[[0,2]],axis=1)
        ids = np.flatnonzero((radius>.052)&(radius<.054)&(centers[:,1]>.852)&(centers[:,1]<.878))
        if len(ids)<128:
            raise ValueError("Insufficient reference flank triangles")
        angle = np.arctan2(centers[ids,2]-CENTER[2],centers[ids,0]-CENTER[0])
        ids = ids[np.argsort(angle,kind="stable")]
        ids = ids[np.linspace(0,len(ids)-1,128,dtype=int)]
        points = a[ids].mean(axis=1)
        ref_uv = au[ids].mean(axis=1)
        mesh = trimesh.Trimesh(vertices=b.reshape(-1,3),faces=np.arange(len(b)*3).reshape(-1,3),process=False)
        closest, distance, face = trimesh.proximity.closest_point_naive(mesh,points)
        valid = distance<=SURFACE_TOL_M
        bary = trimesh.triangles.points_to_barycentric(b[face],closest)
        valid &= np.isfinite(bary).all(axis=1)
        if not valid.any():
            return dict(result,status="unresolved",reason="no_registered_surface",probes=128)
        uv = np.einsum("ij,ijk->ik",bary[valid],bu[face[valid]])
        expected, actual = sample(ref_uv[valid],ai),sample(uv,bi)
        diff = np.abs(expected-actual)
        return dict(result,status="compared" if valid.all() else "partial",probes=128,
                    matched=int(valid.sum()),unresolved=int((~valid).sum()),
                    changed_rgb=int(np.any(diff!=0,axis=1).sum()),
                    mean_absolute_rgb_error=float(diff.mean()),max_rgb_error=int(diff.max()),
                    max_surface_distance_m=float(distance.max()))
    except (ValueError,KeyError,IndexError,TypeError) as exc:
        return dict(result,status="unresolved",reason=str(exc))


def controls():
    source = build()
    return dict(schema="daedalus.label_roll_texture_controls.v1",synthetic=True,
                identity=compare(source),shifted_uv=compare(shifted_control(source)))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls",action="store_true")
    g.add_argument("--candidate",type=Path)
    a=p.parse_args()
    if a.candidate and a.candidate.stat().st_size>MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    print(json.dumps(controls() if a.controls else compare(a.candidate.read_bytes()),indent=2,allow_nan=False))
