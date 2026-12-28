"""Decode a projected planar tag with and without a synthetic opaque guard."""
import json
from pathlib import Path

import numpy as np

from scripts import tag_turn_guard_view as view


def frame(camera, origin, axes, pixels, guard_xy=None):
    image = np.full((camera["height"], camera["width"]), 200, dtype=np.uint8)
    corners = origin + np.array([[0,0],[0,1],[1,0],[1,1]]) @ axes.T
    x0,y0 = np.maximum(0, np.floor(corners.min(axis=0)).astype(int))
    x1,y1 = np.minimum(image.shape[::-1], np.ceil(corners.max(axis=0)).astype(int))
    y,x = np.mgrid[y0:y1,x0:x1]
    uv = (np.stack((x,y),axis=-1)+.5-origin) @ np.linalg.inv(axes).T
    inside = np.all((uv>=0)&(uv<1), axis=-1)
    i,j = (uv[inside]*pixels.shape[::-1]).astype(int).T
    image[y[inside], x[inside]] = pixels[j,i]
    if guard_xy is not None:
        y,x = np.ogrid[:image.shape[0],:image.shape[1]]
        lo,hi = guard_xy.min(axis=0),guard_xy.max(axis=0)
        mask = (x+.5>=lo[0]) & (x+.5<=hi[0]) & (y+.5>=lo[1]) & (y+.5<=hi[1])
        image[mask] = 64
    return image


def report():
    import cv2
    from scripts.prepare_fiducial_target import detected_ids
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    source,base,pixels = view.payload.inputs()
    lens = json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/tag-lens-v1.json").read_bytes())
    if lens["source_sha256"] != view.payload.tag.sha(source):
        raise ValueError("Unexpected plate")
    results = []
    for angle,dx in [(50,0.),(50,.4),(lens["selected_vfov_deg"],lens["offset_m"])]:
        camera = view.camera_at(dict(base,vfov_deg=angle),dx)
        guard = view.guard.guard(np.asarray(base["target"]),70)
        xy,_ = view.payload.tag.project(guard.reshape(-1,3),**camera)
        poses = list(zip(*view.payload.projection(source,camera)))
        row = dict(vfov_deg=angle,offset_m=dx)
        for name,mask in (("clear",None),("guarded",xy)):
            row[name] = [detected_ids(frame(camera,a,b,pixels,mask),dictionary) for a,b in poses]
        results.append(row)
    return dict(schema="daedalus.tag_decode.v1",source_sha256=lens["source_sha256"],
                opencv=cv2.__version__,times_s=view.payload.audit.channel.TIMES.tolist(),views=results,
                scope="Nearest projected source tag and opaque guard on flat gray background. "
                      "No other scene shading, noise, distortion, optimizer or hardware measurements.")


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,allow_nan=False))
