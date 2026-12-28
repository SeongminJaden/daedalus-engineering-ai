"""Original synthetic 80 × 50 mm inspection PCB with instanced PBR packages."""
import argparse
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

from scripts.prepare_animated_slide import parse

SCALE = 24  # texels/mm
OUT = Path("artifacts/beta/pcb-cell")


def artwork():
    im = Image.new("RGB", (80*SCALE, 50*SCALE), (19, 71, 55))
    draw = ImageDraw.Draw(im)
    silk = (222, 226, 202)
    def line(points, color, width):
        draw.line([(round(x*SCALE), round(z*SCALE)) for x,z in points], fill=color, width=round(width*SCALE))
    def caption(x,z,text,size):
        draw.text((round(x*SCALE),round(z*SCALE)), text, font=ImageFont.load_default(size=round(size*SCALE)), fill=silk)
    for j in range(12):
        z = 14.5+j
        for side in (-1,1):
            x = 36+side*7.2
            last = 12.0 if side<0 else 61.0
            path=[(x,z),(x+side*(2.5+j*.20),z),(x+side*(6.5+j*.20),z+4),(last,z+4)]
            line(path,(38,104,74),.20)
    for j in range(8):
        x = 32.5+j
        line([(x,27),(x,30+j*.32),(x+4,34+j*.32),(51+j*1.25,34+j*.32),
              (54+j*1.25,37+j*.32),(54+j*1.25,41)],(38,104,74),.20)
    for x,z in [(6,5),(74,5),(6,45),(74,45)]:
        draw.ellipse(((x-1.55)*SCALE,(z-1.55)*SCALE,(x+1.55)*SCALE,(z+1.55)*SCALE),
                     outline=silk,width=4)
    line([(29,13),(29,12.5),(42.8,12.5),(43.4,13.1),(43.4,27.6),(29,27.6),(29,13)],silk,.14)
    caption(30,9.4,"U1  /  LOGIC",1.7)
    caption(4,34,"FIELD I/O",2.5)
    caption(4,37,"REV  C    /    08",1.6)
    caption(49,2.8,"PWR",2)
    caption(62.2,7.6,"+",2.8)
    caption(63.2,24,"C2  +",1.9)
    caption(46,43,"J2    SERIAL",1.8)
    caption(3,9,"J1",1.8)
    return im


def build():
    scene=trimesh.Scene()
    def mat(name,rgb,metal,rough,texture=None):
        return trimesh.visual.material.PBRMaterial(name=name,baseColorFactor=[*rgb,255],
                metallicFactor=metal,roughnessFactor=rough,baseColorTexture=texture)
    mask=mat("Emerald solder mask",[255]*3,.18,.47,artwork())
    fr4=mat("FR4 board edge",[81,90,55],0,.85)
    mold=mat("Molded epoxy",[33,35,37],0,.68)
    silver=mat("Tinned termination",[198,202,209],.88,.24)
    gold=mat("Gold plated copper",[218,174,82],.85,.31)
    ceramic=mat("X7R ceramic",[170,115,74],0,.48)
    ink=mat("Ivory marking",[221,224,204],0,.60)
    blue=mat("Anodized capacitor sleeve",[44,76,111],.42,.34)
    def geom(name,mesh,material,uv=None):
        mesh.vertices *= .001
        mesh.visual=trimesh.visual.TextureVisuals(uv=uv,material=material)
        scene.geometry[name]=mesh
    def box(name,x,y,z,material):
        geom(name,trimesh.creation.box(extents=[x,y,z]),material)
    def cyl(name,r,h,material):
        mesh=trimesh.creation.cylinder(radius=r,height=h,sections=40)
        mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        geom(name,mesh,material)
    def place(mesh,name,x,y,z):
        scene.graph.update(frame_to=name,matrix=trimesh.transformations.translation_matrix(
            [(x-40)*.001,y*.001,(z-25)*.001]),geometry=mesh)
    box("board-laminate",80,1.6,50,fr4); place("board-laminate","PCB substrate",40,-.8,25)
    plane=trimesh.Trimesh(vertices=[[-40,0,-25],[40,0,-25],[40,0,25],[-40,0,25]],
                          faces=[[0,2,1],[0,3,2]],process=False)
    geom("artwork",plane,mask,[[0,1],[1,1],[1,0],[0,0]]); place("artwork","Mask and legends",40,.006,25)
    box("QFP-body",12,1.8,12,mold); place("QFP-body","U1 package",36,1.08,20)
    box("QFP-x-lead",1.4,.22,.43,silver); box("QFP-z-lead",.43,.22,1.4,silver)
    for j in range(12):
        for side in (-1,1):
            place("QFP-x-lead",f"U1 X {side} {j}",36+side*6.65,.18,14.5+j)
            place("QFP-z-lead",f"U1 Z {side} {j}",30.5+j,.18,20+side*6.65)
    cyl("pin-one-dot",.45,.04,ink); place("pin-one-dot","U1 pin 1",31.3,2,15.3)
    box("chip-resistor",2.4,.75,1.25,mold); box("ceramic-chip",2.4,.75,1.25,ceramic)
    box("smd-end",.5,.79,1.30,silver)
    for bank,(x,body) in enumerate(((13,"chip-resistor"),(58,"ceramic-chip"))):
        for j in range(10):
            z=15.8+j*1.85
            place(body,f"SMD {bank} {j}",x,.43,z)
            for s in (-1,1): place("smd-end",f"end {bank} {j} {s}",x+s*1.0,.43,z)
    box("header-housing",18,2.4,3.2,mold); box("header-pin",.65,5.4,.65,gold)
    for n,x,z in [(1,17,7),(2,59,42)]:
        place("header-housing",f"J{n} insulator",x,1.25,z)
        for j in range(7): place("header-pin",f"J{n} pin {j+1}",x+(j-3)*2.54,2.77,z)
    cyl("cap-can",2.75,4.8,blue); cyl("cap-lid",2.49,.14,silver)
    box("cap-negative-stripe",.7,.06,3.0,ink)
    for j,z in enumerate((12,23)):
        place("cap-can",f"C{j+1} can",69,2.44,z)
        place("cap-lid",f"C{j+1} lid",69,4.91,z)
        place("cap-negative-stripe",f"C{j+1} negative",70.65,5.01,z)
    cyl("fiducial",.95,.045,gold)
    for j,(x,z) in enumerate(((6,5),(74,5),(6,45),(74,45))):
        place("fiducial",f"Alignment target {j}",x,.04,z)
    return scene.export(file_type="glb")


def inspect(blob):
    doc,raw=parse(blob)
    nodes=[n for n in doc["nodes"] if "mesh" in n]
    counts=Counter(doc["meshes"][n["mesh"]]["name"] for n in nodes)
    primitive_faces=[sum(doc["accessors"][p["indices"]]["count"]//3 for p in m["primitives"]) for m in doc["meshes"]]
    view=doc["bufferViews"][doc["images"][0]["bufferView"]]
    texture=Image.open(io.BytesIO(raw[view.get("byteOffset",0):view.get("byteOffset",0)+view["byteLength"]]))
    image=np.asarray(texture.convert("RGB"))
    return dict(sha256=hashlib.sha256(blob).hexdigest(),file_bytes=len(blob),mesh_nodes=len(nodes),unique_meshes=len(counts),
                unique_triangles=sum(primitive_faces),instanced_triangles=sum(primitive_faces[n["mesh"]] for n in nodes),
                material_count=len(doc["materials"]),instances=dict(sorted(counts.items())),texture_px=list(texture.size),
                trace_pixels=int(np.all(image==[38,104,74],axis=2).sum()),silkscreen_pixels=int(np.all(image==[222,226,202],axis=2).sum()),
                trace_width_texels=round(.20*SCALE),board_size_mm=[80,50,1.6],
                scope="Original synthetic inspection asset. Routed artwork, package markings and discrete geometry; no electrical netlist.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=OUT)
    folder=parser.parse_args().output_dir
    folder.mkdir(parents=True,exist_ok=True)
    blob=build()
    (folder/"inspection-pcb.glb").write_bytes(blob)
    (folder/"inspection-pcb.json").write_text(json.dumps(inspect(blob),indent=2,sort_keys=True)+"\n")
