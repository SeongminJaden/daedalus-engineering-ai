"""Select a single overhead field of view for all 100 rotating tag cell centers."""
import json
import math

import numpy as np

from scripts import tag_turn_border as border
from scripts.tag_turn_mount import window

view = border.view


def bounds(camera, radius):
    height = camera["eye"][1]-camera["target"][1]
    pitch = 2*height*math.tan(math.radians(camera["vfov_deg"])/2)/camera["height"]
    if radius+pitch/2 >= min(camera["height"],camera["width"])*pitch/2:
        return None
    return window(-radius, pitch/2, camera["width"]*pitch/2, .035, .1/height)


def report():
    blob, base, pixels = view.payload.inputs()
    uv, groups = border.regions()
    # The four outer cell centers bound the affine grid at every in-plane rotation.
    corners = [view.payload.audit.trajectory(blob,(u,1-v))[0] for u in (.05,.95) for v in (.05,.95)]
    radius = float(np.linalg.norm(np.array(corners)-base["target"],axis=1).max())
    rows = []
    for angle in (50,55,60,65):
        limits = bounds(dict(base,vfov_deg=angle),radius)
        rows.append(dict(vfov_deg=angle,open_offset_m=limits))
    selected = next(row for row in rows if row["open_offset_m"])
    dx = sum(selected["open_offset_m"])/2
    lens = dict(base,vfov_deg=selected["vfov_deg"])
    visible = border.coverage(blob,lens,dx,uv)
    camera = view.camera_at(lens,dx)
    origin, axes = view.payload.projection(blob,camera)
    xy = np.floor(origin[:,:,None]+axes@uv)+.5
    actual = np.linalg.solve(axes,xy-origin[:,:,None])
    if not np.all((actual>=0)&(actual<1)):
        raise ValueError("Probe outside plate")
    x,y = (actual*160).astype(int).transpose(1,0,2)
    i,j = (uv*160).astype(int)
    matched = visible & (pixels[y,x]==pixels[j,i])
    return dict(schema="daedalus.tag_lens.v1",source_sha256=view.payload.tag.sha(blob),
                radius_m=radius,options=rows,selected_vfov_deg=selected["vfov_deg"],offset_m=dx,
                times_s=view.payload.audit.channel.TIMES.tolist(),visible=visible.sum(axis=1).tolist(),
                matched={k:matched[:,mask].sum(axis=1).tolist() for k,mask in groups.items()},
                scope="Narrowest listed field with a sufficient guard and frame interval. Other scene "
                      "geometry and nearest texels checked at nine poses. No distortion or detection model.")


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,allow_nan=False))
