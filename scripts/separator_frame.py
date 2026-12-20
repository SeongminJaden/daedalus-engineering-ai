"""Check world-frame landmarks before comparing projected separator decisions."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.isolate_jacket_separator import DATA, NAMES

SOURCE = "2fac15e4f75b58a98aa506b117f87cff8b928eea349f20c99c40cebda1bc2fa7"
STATIONS_M = (.100,.350,.50801,.720,1.050)
LIMIT_MM = .2


def landmarks(blob):
    if blob[:4]!=b"glTF" or blob[16:20]!=b"JSON":
        raise ValueError("Expected a binary glTF file")
    header = json.loads(blob[20:20+int.from_bytes(blob[12:16],"little")])
    if any("uri" in item for group in ("buffers","images") for item in header.get(group,[])):
        raise ValueError("Expected embedded assets")
    names = [node.get("name") for node in header["nodes"]]
    for name in NAMES:
        if names.count(name)!=1:
            raise ValueError(f"Expected one node named {name}")
    scene = trimesh.load_scene(BytesIO(blob),file_type="glb",process=False)
    result = {}
    for name in NAMES:
        if name not in scene.graph.nodes_geometry:
            raise ValueError(f"Missing geometry on {name}")
        pose,key = scene.graph[name]
        mesh = scene.geometry[key].copy().apply_transform(pose)
        if not np.isfinite(mesh.vertices).all() or mesh.is_empty:
            raise ValueError(f"Invalid vertices on {name}")
        endpoints = mesh.bounds[:,0]
        if abs(endpoints[1]-endpoints[0]-1.150)>.001:
            raise ValueError(f"Check metre scale or orientation on {name}")
        centers = []
        for x in STATIONS_M:
            points = trimesh.intersections.mesh_plane(mesh,[1,0,0],[x,0,0]).reshape(-1,3)
            if not len(points):
                raise ValueError(f"Missing section at {x} m on {name}")
            centers.extend((points.min(axis=0)[1:]+points.max(axis=0)[1:])/2)
        result[name] = np.r_[endpoints,centers]*1000
    return result


def check_frame(blob):
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest()!=SOURCE:
        raise ValueError("Changed frame reference")
    baseline,current = landmarks(source),landmarks(blob)
    errors = {name:float(np.max(np.abs(current[name]-baseline[name]))) for name in NAMES}
    if not all(v<=LIMIT_MM for v in errors.values()):
        raise ValueError(f"Registration or geometry outside {LIMIT_MM} mm screen: {errors}")
    return dict(source_sha256=SOURCE,stations_m=STATIONS_M,limit_mm=LIMIT_MM,max_component_error_mm=errors)
