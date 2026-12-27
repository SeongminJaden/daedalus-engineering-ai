"""Screen geometric visibility of registered texture cues during source motion."""
import json

import numpy as np

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_label_roll_texture_motion import build, sha
from scripts.prepare_workcell_label_roll import CENTER
from scripts.project_complex_workcell_motion import project
from scripts.review_label_roll_texture_motion import binding, sample
from scripts.screen_label_roll_motion_camera import CAMERAS, TIMES, offsets
from scripts.review_label_roll_motion_camera import scene_parts

BACKGROUND = (35,58,91)
COUNT = 32


def probe_coordinates(blob):
    triangles, uv, image = binding(blob)
    centers = triangles.mean(axis=1)
    radius = np.linalg.norm(centers[:,[0,2]]-CENTER[[0,2]],axis=1)
    ids = np.flatnonzero((radius>.052)&(radius<.054)&(centers[:,1]>.859)&(centers[:,1]<.871))
    if len(ids)<COUNT:
        raise ValueError("Insufficient flank samples")
    angle = np.arctan2(centers[ids,2]-CENTER[2],centers[ids,0]-CENTER[0])
    ids = ids[np.argsort(angle,kind="stable")]
    ids = ids[np.linspace(0,len(ids)-1,COUNT,dtype=int)]
    return centers[ids],uv[ids].mean(axis=1),image


def probes(blob):
    points, uv, image = probe_coordinates(blob)
    return points,sample(uv,image)


def audit():
    source = build()
    points, rgb = probes(source)
    cues = np.any(rgb != BACKGROUND,axis=1)
    meshes, base_max = scene_parts(source)
    views = {}
    for name,eye in CAMERAS.items():
        rows = []
        for time in TIMES:
            shifts = offsets(source,time)
            moved = points+shifts["label-roll-spool"]
            if min(float(moved[:,0].min()),eye[0])<=base_max:
                raise ValueError("Base scene can occlude camera rays")
            pixels,_ = project(moved,eye,CENTER+[0,.865,0],[0,0,-1])
            triangles = np.concatenate([meshes[n].triangles+shifts.get(n,np.zeros(3)) for n in sorted(meshes)])
            visible,unresolved = [],[]
            for i,(point,pixel) in enumerate(zip(moved,pixels,strict=True)):
                ray = point-np.asarray(eye)
                distance = np.linalg.norm(ray)
                hit = first_hit(triangles,eye,ray/distance)
                if not np.isfinite(hit) or hit>distance+1e-6:
                    unresolved.append(i)
                elif hit>=distance-1e-6 and 0<=pixel[0]<1280 and 0<=pixel[1]<720:
                    visible.append(i)
            rows.append(dict(time_s=time,visible=visible,unresolved=unresolved,
                             visible_cues=[i for i in visible if cues[i]]))
        views[name] = dict(eye_m=eye,rows=rows)
    return dict(schema="daedalus.label_roll_texture_visibility.v1",source_sha256=sha(source),
                probes=[dict(id=i,point_m=p.tolist(),rgb=c.tolist(),cue=bool(q))
                        for i,(p,c,q) in enumerate(zip(points,rgb,cues,strict=True))],
                views=views,scope="Fixed pinhole projection and double-sided source triangle rays to 32 flank probes. "
                                  "A cue is a non-background source texel. No rendered detection or physical camera measurement.")


if __name__ == "__main__":
    print(json.dumps(audit(),indent=2,allow_nan=False))
