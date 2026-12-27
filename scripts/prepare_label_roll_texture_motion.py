"""Author an embedded directional texture on the synthetic moving label spool."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_textured_bank import accessor
from scripts.prepare_workcell_label_roll import CENTER
from scripts.prepare_workcell_label_roll_motion import build as motion_source, sha

SPOOL = "label-roll-spool"
SOURCE_SHA = "34171f92958b1c796b63c9bc4fd7c5e8e7fb94ffc8a34900667061c28a201020"


def pattern():
    y, x = np.indices((128, 256))
    rgb = np.empty((128, 256, 3), dtype=np.uint8)
    # Unequal angular sectors and a directional arrow provide distinct orientation cues.
    rgb[:] = [35, 58, 91]
    for start, end, color in ((12, 25, [225, 75, 35]), (47, 71, [35, 195, 125]),
                              (103, 110, [245, 190, 45]), (174, 193, [190, 65, 210])):
        rgb[:, start:end] = color
    arrow = ((x >= 125) & (x < 157) & (abs(y-64) < 9)) | (
        (x >= 151) & (x <= 169) & (abs(y-64) < (170-x)*1.4))
    rgb[arrow] = [245, 245, 235]
    rgb[(y >= 104) & (y < 109) & (x >= 207) & (x < 236)] = [240, 95, 45]
    return rgb


def build():
    source, _ = motion_source()
    doc, binary = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == SPOOL]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if set(primitive["attributes"]) != {"POSITION"}:
        raise ValueError("Unexpected spool attributes")
    pos = accessor(doc,binary,primitive["attributes"]["POSITION"],5126,"VEC3",3,"<f4")
    ai = primitive["indices"]
    component = doc["accessors"][ai]["componentType"]
    faces = accessor(doc,binary,ai,component,"SCALAR",1,{5123:"<u2",5125:"<u4"}[component]).reshape(-1,3)
    points = pos[faces].reshape(-1,3).astype("<f4")
    u = np.mod(np.arctan2(points[:,2]-CENTER[2], points[:,0]-CENTER[0])/(2*np.pi)+.5, 1.)
    u = u.reshape(-1,3)
    seam = np.ptp(u, axis=1) > .5
    u[seam] += (u[seam] < .5)
    v = np.clip((points[:,1]-.845)/.040,0,1)
    uv = np.column_stack((u.ravel(),v)).astype("<f4")
    indices = np.arange(len(points),dtype="<u4")
    raw = bytearray(binary)
    def append(data):
        raw.extend(bytes(-len(raw)%4))
        index = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0,byteOffset=len(raw),byteLength=len(data)))
        raw.extend(data)
        return index
    def attribute(values,kind,ctype):
        view = append(values.tobytes())
        index = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view,componentType=ctype,count=len(values),type=kind,
                                     min=np.atleast_1d(values.min(axis=0)).tolist(),
                                     max=np.atleast_1d(values.max(axis=0)).tolist()))
        return index
    primitive["attributes"] = dict(POSITION=attribute(points,"VEC3",5126),
                                   TEXCOORD_0=attribute(uv,"VEC2",5126))
    primitive["indices"] = attribute(indices,"SCALAR",5125)
    png = io.BytesIO()
    Image.fromarray(pattern()).save(png,format="PNG")
    image = len(doc["images"])
    doc["images"].append(dict(bufferView=append(png.getvalue()),mimeType="image/png",
                              name="synthetic-spool-direction"))
    doc.setdefault("samplers",[]).append(dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=33071))
    tex = len(doc["textures"])
    doc["textures"].append(dict(source=image,sampler=len(doc["samplers"])-1))
    material = len(doc["materials"])
    doc["materials"].append(dict(name="synthetic-spool-direction",
        pbrMetallicRoughness=dict(baseColorFactor=[1,1,1,1],baseColorTexture=dict(index=tex),
                                   metallicFactor=.3,roughnessFactor=.65)))
    primitive["material"] = material
    doc["buffers"][0]["byteLength"] = len(raw)
    blob = encode(doc,bytes(raw))
    if sha(blob) != SOURCE_SHA:
        raise ValueError("Changed textured motion source")
    return blob


def manifest():
    from scripts.audit_app_input_limits import inspect_glb
    from scripts.beta_input_index import archived_scene_matches, web_sources
    from scripts.estimate_app_input_payload import payload
    from scripts.preflight_app_workcell_motion import animation_bytes
    blob = build()
    doc, _ = parse(blob)
    limits = inspect_glb(blob)
    limits["image_dimensions"] = [list(x) for x in limits["image_dimensions"]]
    sources = web_sources()
    digest = sha(blob)
    exact_matches = sorted(job for job, value in sources.items() if value == digest)
    if exact_matches:
        raise ValueError(f"Previously submitted source bytes: {exact_matches}")
    archive = archived_scene_matches(blob, sources)
    if archive["matching_jobs"]:
        raise ValueError("Previously submitted source")
    return dict(schema="daedalus.label_roll_texture_motion_source.v1", source_sha256=sha(blob),
                bytes=len(blob), input_limits=limits, animation=animation_bytes(doc),
                hypothetical_app_payload=payload(doc, limits["image_dimensions"]), archived_scene_check=archive,
                archived_exact_check=dict(indexed_jobs=len(sources), matching_jobs=exact_matches),
                live_job_list_verified=False, app_approval_verified=False, billing_verified=False,
                scope="Synthetic embedded directional texture on the animated spool. "
                      "Local preflight only. No service run or runtime GPU requirement verified.")


def shifted_control(source):
    doc, binary = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == SPOOL]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    acc = doc["accessors"][primitive["attributes"]["TEXCOORD_0"]]
    view = doc["bufferViews"][acc["bufferView"]]
    data = bytearray(binary)
    uv = np.frombuffer(data,dtype="<f4",count=2*acc["count"],offset=view.get("byteOffset",0)).reshape(-1,2)
    uv[:,0] += .125
    acc["min"],acc["max"] = uv.min(axis=0).tolist(),uv.max(axis=0).tolist()
    return encode(doc,bytes(data))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--output",type=Path)
    g.add_argument("--manifest",action="store_true")
    a=p.parse_args()
    if a.manifest:
        print(json.dumps(manifest(),indent=2,allow_nan=False))
        raise SystemExit
    blob=build()
    with a.output.open("xb") as out:
        out.write(blob)
    print(json.dumps(dict(sha256=sha(blob),bytes=len(blob))))
