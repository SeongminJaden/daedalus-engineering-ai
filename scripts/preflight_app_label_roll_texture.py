"""Compare local packed input costs before any APP host or billing decision."""
import json

import numpy as np

from scripts.audit_app_input_limits import inspect_glb
from scripts.estimate_app_input_payload import payload
from scripts.prepare_animated_slide import parse
from scripts.prepare_label_roll_texture_motion import SPOOL, build
from scripts.prepare_web_textured_bank import accessor
from scripts.prepare_workcell_label_roll import sha
from scripts.prepare_workcell_label_roll_motion import build as plain_motion
from scripts.preflight_app_workcell_motion import animation_bytes


def triangles(blob):
    doc,data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name")==SPOOL]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    pos = accessor(doc,data,primitive["attributes"]["POSITION"],5126,"VEC3",3,"<f4")
    index = primitive["indices"]
    typ = doc["accessors"][index]["componentType"]
    faces = accessor(doc,data,index,typ,"SCALAR",1,{5123:"<u2",5125:"<u4"}[typ]).reshape(-1,3)
    return pos[faces]


def measure(blob):
    doc,_ = parse(blob)
    limits = inspect_glb(blob)
    return dict(sha256=sha(blob),glb_bytes=len(blob),limits=limits,
                payload=payload(doc,limits["image_dimensions"]),animation=animation_bytes(doc))


def report():
    plain,_ = plain_motion()
    textured = build()
    a,_ = parse(plain)
    b,_ = parse(textured)
    if a["nodes"]!=b["nodes"] or a["animations"]!=b["animations"] or not np.array_equal(
            triangles(plain),triangles(textured)):
        raise ValueError("Texture variant changed source triangles or animation")
    x,y = measure(plain),measure(textured)
    if x["limits"]["triangles"]!=y["limits"]["triangles"]:
        raise ValueError("Different scene triangle count")
    return dict(schema="daedalus.app_label_roll_texture_preflight.v1",plain=x,textured=y,
                delta=dict(glb_bytes=y["glb_bytes"]-x["glb_bytes"],
                    packed_accessor_bytes=y["payload"]["packed_accessor_bytes"]-x["payload"]["packed_accessor_bytes"],
                    rgba8_full_mip_bytes=y["payload"]["rgba8_full_mip_bytes"]-x["payload"]["rgba8_full_mip_bytes"],
                    hypothetical_payload_bytes=y["payload"]["hypothetical_payload_bytes"]-x["payload"]["hypothetical_payload_bytes"]),
                spool_triangles_identical=True,animation_declarations_identical=True,
                host_approval_verified=False,device_eligibility_verified=False,billing_verified=False,
                scope="Logical packed mesh accessors and hypothetical RGBA8 full texture mip chains. "
                      "Animation accessors are separate. Driver allocations, runtime VRAM, application overhead "
                      "and cloud costs are unmeasured. No APP run or provisioning.")


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,allow_nan=False))
