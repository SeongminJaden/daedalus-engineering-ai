"""Compare orthographic widths through six exterior bands of the job 415 control."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_selective_rings import selective_mesh
from scripts.check_bushing_silhouette import edges


def compare(data,*,staggered=False):
    path = data/"isolated-bushing-415-source.glb"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=json.loads((data/"bushing-web-415-step-fit.json").read_text())["source_sha256"]:
        raise ValueError("Changed source")
    source = trimesh.load_scene(path,process=False).to_mesh()
    angles = np.arange(256)*180/256
    bands = {1:"lower_flange_bevel",2:"flange",3:"upper_flange_bevel",
             5:"shoulder_bevel",6:"barrel",7:"top_bevel"}
    models = []
    for restore in ((True,) if staggered else (False,True)):
        # Retain the opposite vertex for every omission. Keep the seam gap at two.
        indices = list(range(0,128,2))
        if staggered:
            indices = list(range(0,65,2))+list(range(65,128,2))
        part = selective_mesh(source,indices,retain_flange=True,
                              retain_barrel=True,retain_flange_chamfers=restore)
        blob = part.export(file_type="glb")
        mesh = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False).to_mesh()
        if not mesh.is_volume or mesh.euler_number!=0:
            raise ValueError("Invalid GLB")
        models.append((mesh,dict(faces=len(mesh.faces),glb_bytes=len(blob),bands={})))
        if staggered:
            from scripts.check_bushing_locators import locate
            result = locate(source,mesh,np.array([.8,-.55]),9980,np.arange(256)*360/256)
            models[-1][1].update(glb_sha256=hashlib.sha256(blob).hexdigest(),
                min_gap_um=min(result["clearance_um"]),interferences=result["interferences"],
                locator_views=len(result["clearance_um"]))
    for ring,name in bands.items():
        start,end = source.vertices[ring:ring+2,1]
        heights = start+(end-start)*(np.arange(10)+.5)/10
        def profiles(mesh):
            return np.array([edges(mesh,y,angles) for y in heights])
        baseline = profiles(source)
        for mesh,row in models:
            profile = profiles(mesh)
            loss = (np.diff(baseline,axis=2)-np.diff(profile,axis=2)).squeeze(axis=2)
            i,j = np.unravel_index(abs(loss).argmax(),loss.shape)
            row["bands"][name] = dict(peak_abs_um=float(abs(loss[i,j])),
                signed_loss_um=float(loss[i,j]),height_m=float(heights[i]),angle_deg=float(angles[j]),
                over_25_um=int((abs(loss)>25).sum()))
            if staggered:
                row["bands"][name]["peak_center_um"] = float(abs((profile-baseline).mean(axis=2)).max())
    return dict(source_sha256=digest,views=len(angles),lines_per_band=10,rows=[r for _,r in models])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staggered",action="store_true")
    print(json.dumps(compare(Path("docs/physical_ai"),staggered=parser.parse_args().staggered),indent=2,allow_nan=False))
