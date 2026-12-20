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


def jackets(blob):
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
        result[name] = mesh
    return result


def landmarks(blob, stations=STATIONS_M, *, widths=False):
    result = {}
    for name,mesh in jackets(blob).items():
        endpoints = mesh.bounds[:,0]
        centers = []
        for x in stations:
            points = trimesh.intersections.mesh_plane(mesh,[1,0,0],[x,0,0]).reshape(-1,3)
            if not len(points):
                raise ValueError(f"Missing section at {x} m on {name}")
            lo,hi = points.min(axis=0)[1:],points.max(axis=0)[1:]
            centers.extend(hi-lo if widths else (lo+hi)/2)
        result[name] = np.r_[endpoints,centers]*1000
    return result


def diagnose(blob):
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest()!=SOURCE:
        raise ValueError("Changed frame reference")
    baseline,current = landmarks(source),landmarks(blob)
    errors = {name:float(np.max(np.abs(current[name]-baseline[name]))) for name in NAMES}
    # Estimate translation only. Resample corresponding axial sections for the
    # diagnostic so cable curvature does not turn X motion into a false Y shift.
    dx = float(np.median([current[k][:2]-baseline[k][:2] for k in NAMES]))
    corresponding = landmarks(blob,np.asarray(STATIONS_M)+dx/1000) if dx else current
    shifts = np.array([(corresponding[k][2:]-baseline[k][2:]).reshape(-1,2) for k in NAMES])
    yz = np.median(shifts,axis=(0,1))
    residuals = {}
    for k,delta in zip(NAMES,shifts,strict=True):
        axial = current[k][:2]-baseline[k][:2]-dx
        residuals[k] = dict(endpoint_x_mm=axial.tolist(),section_yz_mm=(delta-yz).tolist(),
                            max_abs_mm=float(max(abs(axial).max(),abs(delta-yz).max())))
    return dict(source_sha256=SOURCE,candidate_sha256=sha256(blob).hexdigest(),
                stations_m=STATIONS_M,limit_mm=LIMIT_MM,max_component_error_mm=errors,
                raw_frame_pass=all(v<=LIMIT_MM for v in errors.values()),
                estimated_common_xyz_mm=[dx,*yz.tolist()],residuals=residuals,
                scope="Median translation estimate from four jackets. No transform is applied to scoring. "
                      "A shared geometric change can mimic a frame shift.")


def check_frame(blob):
    report = diagnose(blob)
    if not report["raw_frame_pass"]:
        raise ValueError(f"Registration or geometry outside {LIMIT_MM} mm screen: {report['max_component_error_mm']}")
    return report
