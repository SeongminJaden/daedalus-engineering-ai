"""Compare orthographic widths through six exterior bands of the job 415 control."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_selective_rings import selective_mesh
from scripts.check_bushing_silhouette import edges


def compare(data):
    path = data/"isolated-bushing-415-source.glb"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=json.loads((data/"bushing-web-415-step-fit.json").read_text())["source_sha256"]:
        raise ValueError("Changed source")
    source = trimesh.load_scene(path,process=False).to_mesh()
    angles = np.arange(256)*180/256
    bands = {1:"lower_flange_bevel",2:"flange",3:"upper_flange_bevel",
             5:"shoulder_bevel",6:"barrel",7:"top_bevel"}
    models = []
    for restore in (False,True):
        part = selective_mesh(source,list(range(0,128,2)),retain_flange=True,
                              retain_barrel=True,retain_flange_chamfers=restore)
        blob = part.export(file_type="glb")
        mesh = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False).to_mesh()
        if not mesh.is_volume or mesh.euler_number!=0:
            raise ValueError("Invalid GLB")
        models.append((mesh,dict(faces=len(mesh.faces),glb_bytes=len(blob),bands={})))
    for ring,name in bands.items():
        start,end = source.vertices[ring:ring+2,1]
        heights = start+(end-start)*(np.arange(10)+.5)/10
        def widths(mesh):
            return np.array([np.diff(edges(mesh,y,angles),axis=1).ravel() for y in heights])
        baseline = widths(source)
        for mesh,row in models:
            loss = baseline-widths(mesh)
            i,j = np.unravel_index(abs(loss).argmax(),loss.shape)
            row["bands"][name] = dict(peak_abs_um=float(abs(loss[i,j])),
                signed_loss_um=float(loss[i,j]),height_m=float(heights[i]),angle_deg=float(angles[j]),
                over_25_um=int((abs(loss)>25).sum()))
    return dict(source_sha256=digest,views=len(angles),lines_per_band=10,rows=[r for _,r in models])


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
