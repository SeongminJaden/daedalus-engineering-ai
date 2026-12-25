"""Build a synthetic threaded-fastener station beside the registered workcell."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_complex_workcell_motion import SOURCE, SHA

ROOT = Path(__file__).resolve().parents[1]
PITCH = .0015
LENGTH = .009
ANGULAR = 128
AXIAL = 96
STATIONS = ((1.34, -.25), (1.51, -.25), (1.34, -.48), (1.51, -.48))


def thread_radius(z, phi, phase=0., clearance=0.):
    cycle = (z/PITCH - phi/(2*np.pi) + phase/(2*np.pi) + .5) % 1 - .5
    crest = np.clip((.42-np.abs(cycle))/.22, 0, 1)
    return .004 + .001*crest + clearance


def thread_mesh(nut=False, phase=0.):
    phi = np.arange(ANGULAR)*2*np.pi/ANGULAR
    z = np.linspace(0, LENGTH, AXIAL+1)
    radius = thread_radius(z[:, None], phi[None, :], phase, .00012 if nut else 0.)
    rings = np.stack((radius*np.cos(phi), radius*np.sin(phi), np.broadcast_to(z[:, None], radius.shape)), axis=2)
    vertices = rings.reshape(-1, 3).tolist()
    faces = []
    def side(base, count, reverse=False):
        for j in range(count-1):
            for i in range(ANGULAR):
                a = base+j*ANGULAR+i
                b = base+j*ANGULAR+(i+1)%ANGULAR
                pair = [(a,b,b+ANGULAR),(a,b+ANGULAR,a+ANGULAR)]
                faces.extend([tuple(reversed(f)) for f in pair] if reverse else pair)
    side(0, len(z), reverse=nut)
    if nut:
        outer = len(vertices)
        for height in (0., LENGTH):
            vertices.extend(np.column_stack((.008*np.cos(phi), .008*np.sin(phi), np.full(ANGULAR,height))).tolist())
        side(outer, 2)
        for i in range(ANGULAR):
            n = (i+1)%ANGULAR
            top, bottom = AXIAL*ANGULAR, 0
            ot, ob = outer+ANGULAR, outer
            faces.extend([(bottom+i,ob+n,ob+i),(bottom+i,bottom+n,ob+n),
                          (top+i,ot+i,ot+n),(top+i,ot+n,top+n)])
    else:
        bottom, top = len(vertices), len(vertices)+1
        vertices.extend([(0,0,0),(0,0,LENGTH)])
        for i in range(ANGULAR):
            n = (i+1)%ANGULAR
            faces.extend([(bottom,n,i),(top,AXIAL*ANGULAR+i,AXIAL*ANGULAR+n)])
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    if not mesh.is_watertight or mesh.volume <= 0:
        raise ValueError("Thread mesh is not a positive closed volume")
    # Local axial +Z becomes glTF +Y.
    mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1,0,0]))
    return mesh


def build(control=False):
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Changed registered workcell")
    scene = trimesh.load_scene(io.BytesIO(raw), file_type="glb", process=False)
    original_nodes = tuple(scene.graph.nodes_geometry)
    def add(name, mesh, color):
        mesh.visual.vertex_colors = color
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    steel, frame = [167,180,192,255], [62,79,93,255]
    add("thread-station-plate", trimesh.creation.box([.38,.02,.45],
        transform=trimesh.transformations.translation_matrix([1.43,.74,-.365])), frame)
    for i, x in enumerate((1.27,1.59)):
        add(f"thread-station-support-{i}", trimesh.creation.box([.025,.73,.025],
            transform=trimesh.transformations.translation_matrix([x,.365,-.365])), frame)
    for i,(x,z) in enumerate(STATIONS):
        screw = thread_mesh(phase=np.pi/4 if control and i == 0 else 0.)
        nut = thread_mesh(nut=True)
        for label,mesh in (("screw",screw),("nut",nut)):
            mesh.apply_translation([x,.75,z])
            add(f"thread-{label}-{i}",mesh,steel)
        head = trimesh.creation.cylinder(radius=.008, height=.003, sections=6)
        head.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        head.apply_translation([x,.75+LENGTH+.0015,z])
        add(f"thread-head-{i}",head,steel)
    blob = scene.export(file_type="glb")
    check = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    if set(check.graph.nodes_geometry) != set(scene.graph.nodes_geometry):
        raise ValueError("Export changed node roster")
    for name in original_nodes:
        a, g = scene.graph[name]
        b, h = check.graph[name]
        before = scene.geometry[g].copy().apply_transform(a)
        after = check.geometry[h].copy().apply_transform(b)
        if (not np.array_equal(before.faces, after.faces)
                or before.vertices.shape != after.vertices.shape
                or not np.allclose(before.vertices, after.vertices, atol=1e-7, rtol=0)
                or before.visual.kind != after.visual.kind):
            raise ValueError("Export changed registered geometry: " + name)
        if before.visual.kind == "texture":
            if (not np.allclose(before.visual.uv, after.visual.uv, atol=1e-7, rtol=0)
                    or not np.array_equal(np.asarray(before.visual.material.baseColorTexture.convert("RGBA")),
                                          np.asarray(after.visual.material.baseColorTexture.convert("RGBA")))):
                raise ValueError("Export changed registered texture: " + name)
    return blob


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output-dir", required=True, type=Path, help="New directory; never overwrite")
    args = p.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    for name, control in (("threaded-workcell.glb",False),("phase-control.glb",True)):
        blob = build(control)
        with (args.output_dir/name).open("xb") as f:
            f.write(blob)
        print(name, len(blob), digest(blob))
