"""Exhaustive base-colour texture and class-margin audit for four WEB 392 pad IDs."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh
import DracoPy

from scripts.prepare_animated_slide import parse

DATA=Path("artifacts/beta/label-strip-001")
SOURCE=("labels.glb","751ae81741918fbb0b6d9f40206c800a8dd2f41f80415bea01cb3f0a48549a54")
RETURN=("labels_glb.low.glb","785256a6f824b5becac3a7528620332de9dc9b34b0e82721f2391e548d069a18")


def linear(rgb):
    x=np.asarray(rgb,dtype=float)/255
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)


def margin(x,palette,label):
    """Distance in max-channel norm to the nearest Euclidean class bisector."""
    rivals=[]
    a=palette[label]
    for i,b in enumerate(palette):
        if i==label:
            continue
        denominator=2*np.abs(a-b).sum()
        if not denominator:
            raise ValueError("Duplicate class colours")
        distance=(np.sum((x-b)**2)-np.sum((x-a)**2))/denominator
        rivals.append((float(distance),i))
    return min(rivals)


def pinned(ref):
    blob=(DATA/ref[0]).read_bytes()
    if hashlib.sha256(blob).hexdigest()!=ref[1]:
        raise ValueError("Unexpected mesh digest")
    return blob


def region(xs):
    labels=np.rint(xs/.03).astype(int)
    if np.any(labels<0) or np.any(labels>3) or np.any(np.abs(xs-labels*.03)>=.015):
        raise ValueError("Geometry outside pad regions")
    return labels


def report():
    source,returned=map(pinned,(SOURCE,RETURN))
    part,=trimesh.load_scene(io.BytesIO(source),file_type="glb",process=False).dump()
    labels=region(part.vertices[:,0])
    # glTF vertex colours are linear. These source labels use channel extrema.
    palette=[]
    for i in range(4):
        rgb,=np.unique(part.visual.vertex_colors[labels==i,:3],axis=0)
        palette.append(rgb/255.)
    palette=np.array(palette)
    doc,raw=parse(returned)
    if doc["nodes"] != [{"mesh":0,"name":"geometry_0"}]:
        raise ValueError("Expected the archived identity mesh transform")
    by_material={}
    for primitive in doc["meshes"][0]["primitives"]:
        ext=primitive["extensions"]["KHR_draco_mesh_compression"]
        v=doc["bufferViews"][ext["bufferView"]]
        start=v.get("byteOffset",0)
        decoded=DracoPy.decode(raw[start:start+v["byteLength"]])
        label,=set(region(decoded.points[:,0]))
        mat_id=primitive["material"]
        if by_material.setdefault(mat_id,int(label))!=label or "COLOR_0" in primitive["attributes"]:
            raise ValueError("Ambiguous material label or vertex modulation")
    rows=[]
    for mat_id,mat in enumerate(doc["materials"]):
        p=mat["pbrMetallicRoughness"]
        if p.get("baseColorFactor",[1]*4)!=[1]*4 or mat.get("alphaMode","OPAQUE")!="OPAQUE":
            raise ValueError("Unexpected base-colour modulation")
        tex=doc["textures"][p["baseColorTexture"]["index"]]
        idx=tex["source"]
        v=doc["bufferViews"][doc["images"][idx]["bufferView"]]
        start=v.get("byteOffset",0)
        im=np.asarray(Image.open(io.BytesIO(raw[start:start+v["byteLength"]])).convert("RGB"))
        colours=np.unique(im.reshape(-1,3),axis=0)
        label=by_material[mat_id]
        bound,rival=min(margin(linear(c),palette,label) for c in colours)
        rows.append(dict(material_index=mat_id,pad=label,image=idx,texels=int(im.shape[0]*im.shape[1]),
                         unique_rgb=colours.tolist(),minimum_linear_rgb_linf_margin=bound,nearest_rival=rival))
    if len({r["image"] for r in rows})!=len(doc["images"]) or set(by_material.values())!=set(range(4)):
        raise ValueError("Incomplete texture or pad assignment")
    worst=min(rows,key=lambda r:r["minimum_linear_rgb_linf_margin"])
    return dict(job=392,source_sha256=SOURCE[1],returned_sha256=RETURN[1],materials=rows,
                texels=sum(r["texels"] for r in rows),worst=worst,
                scope="Source vertex palette in linear RGB; embedded JPEG base colours decoded from sRGB. "
                      "Every image texel is checked. Spatially constant images retain their colours under "
                      "normalized within-image filtering. Margin is for unrestricted linear RGB perturbations "
                      "in a nearest-palette decoder; lighting, pixel mixing between pads, human reading and text are untested.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
