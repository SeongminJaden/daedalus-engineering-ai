"""Screen projected and occluded texture anchors on the rotating spool."""
import io
import json
import subprocess
import sys

import numpy as np
from scipy.spatial.transform import Rotation
import trimesh

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_complex_workcell_motion import SOURCE
from scripts.prepare_label_roll_rotation import PIVOT, ANGLE_DEG, build, source_build, SPOOL, sha, SOURCE_SHA
from scripts.prepare_workcell_label_roll_motion import TIMES, TRACKS
from scripts.project_complex_workcell_motion import project
from scripts.review_workcell_label_roll import mesh_at
from scripts.screen_workcell_label_roll_camera import VIEWS
from scripts.prepare_workcell_label_roll import CENTER

ANCHORS = {"orange_band": (.07,.5), "green_band": (.235,.5),
           "arrow": (.56,.5), "purple_band": (.70,.5)}


def anchor(vertices, faces, uv, target):
    """Find the outermost surface point at a UV coordinate."""
    tri = np.asarray(uv)[faces]
    a, b, c = tri[:,0], tri[:,1], tri[:,2]
    u, v = b-a, c-a
    det = u[:,0]*v[:,1]-u[:,1]*v[:,0]
    ok = np.abs(det)>1e-12
    d = np.asarray(target)-a
    s, t = np.zeros(len(a)), np.zeros(len(a))
    s[ok]=(d[ok,0]*v[ok,1]-d[ok,1]*v[ok,0])/det[ok]
    t[ok]=(u[ok,0]*d[ok,1]-u[ok,1]*d[ok,0])/det[ok]
    ok &= (s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)
    ids = np.flatnonzero(ok)
    if not len(ids):
        raise ValueError("UV anchor outside source triangles")
    weights = np.column_stack((1-s[ids]-t[ids],s[ids],t[ids]))
    points = np.einsum("ij,ijk->ik",weights,np.asarray(vertices)[faces[ids]])
    radius = np.linalg.norm((points-PIVOT)[:,[0,2]],axis=1)
    best = int(np.argmax(radius))
    return points[best], int(ids[best]), weights[best]


def report(views_to_screen=None):
    source = source_build()
    if sha(source)!=SOURCE_SHA:
        raise ValueError("Changed source")
    candidate = build()
    scene = trimesh.load_scene(io.BytesIO(source),file_type="glb",process=False)
    spool = scene.geometry[SPOOL]
    names = sorted(n for n in scene.graph.nodes_geometry if n.startswith("label-roll-"))
    if len(names)!=6:
        raise ValueError("Changed fixture")
    meshes = {n:mesh_at(scene,n) for n in names}
    base_max = float(trimesh.load_scene(SOURCE,process=False).bounds[1,0])
    points = {}
    for name, uv in ANCHORS.items():
        point, face, weights = anchor(spool.vertices,spool.faces,spool.visual.uv,uv)
        points[name]=dict(point=point,face=face,weights=weights)
    views = {}
    for view, eye in (VIEWS if views_to_screen is None else views_to_screen).items():
        eye=np.asarray(eye)
        rows=[]
        for tick in (0,4,8):
            shift=np.asarray(TRACKS[SPOOL][tick])
            angle=np.deg2rad(ANGLE_DEG*TIMES[tick]/TIMES[-1])
            rot=Rotation.from_rotvec([0,angle,0])
            for rotated in (False,True):
                tris=[]
                for n in names:
                    tri=meshes[n].triangles
                    if n==SPOOL and rotated:
                        tri=rot.apply((tri-PIVOT).reshape(-1,3)).reshape(tri.shape)+PIVOT
                    tris.append(tri+np.asarray(TRACKS[n][tick] if n in TRACKS else [0,0,0]))
                triangles=np.concatenate(tris)
                for name, item in points.items():
                    point=item["point"]
                    p=(rot.apply(point-PIVOT)+PIVOT if rotated else point)+shift
                    if min(p[0],eye[0])<=base_max:
                        raise ValueError("Base may occlude the ray")
                    pixel,_=project(p[None,:],eye,CENTER+[0,.865,0],[0,0,-1])
                    pixel=pixel[0]
                    delta=p-eye
                    distance=float(np.linalg.norm(delta))
                    hit,_=first_hit(triangles,eye,delta/distance,with_index=True)
                    if not np.isfinite(hit) or hit>distance+1e-6:
                        status="unresolved"
                    elif hit<distance-1e-6:
                        status="occluded"
                    elif not (0<=pixel[0]<1280 and 0<=pixel[1]<720):
                        status="out_of_frame"
                    else:
                        status="visible"
                    rows.append(dict(time_s=TIMES[tick],rotation=rotated,anchor=name,
                                     pixel_xy=pixel.tolist(),status=status))
        views[view]=rows
    return dict(schema="daedalus.label_roll_rotation_cues.v1",source_sha256=SOURCE_SHA,
                candidate_sha256=sha(candidate),anchor_uv=ANCHORS,
                anchors={k:dict(point_m=v["point"].tolist(),face=v["face"],weights=v["weights"].tolist())
                         for k,v in points.items()},views=views,
                scope="Four outermost UV anchors, three times and two fixed pinhole cameras. "
                      "Double-sided first-hit rays through six fixture meshes; the base is excluded "
                      "by an X-bound check. Visibility is sampled geometry only, without rendering or detection.")


if __name__=="__main__":
    if "--worker" in sys.argv:
        result=report()
    else:
        proc=subprocess.run([sys.executable,"-m",__spec__.name,"--worker"],
                            capture_output=True,text=True,check=True,timeout=120)
        result=json.loads(proc.stdout)
    print(json.dumps(result,indent=2,allow_nan=False))
