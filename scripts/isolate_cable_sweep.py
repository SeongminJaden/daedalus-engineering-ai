"""Export the unmodified source cable 2 in its workcell frame for a preset control."""
import hashlib
import io
import json

import numpy as np
import trimesh

from scripts.workcell_cable_sweep import ROOT, contacts


def prepare():
    source=ROOT/"complex-workcell-001.glb"
    plan=json.loads((ROOT/"workcell-web-400-cable-sweep.json").read_bytes())
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    if digest!=plan["sha256"]["source"]:
        raise ValueError("Wrong workcell source")
    scene=trimesh.load_scene(source,process=False)
    pose,name=scene.graph["cable-2"]
    cable=scene.geometry[name].copy().apply_transform(pose)
    out=trimesh.Scene()
    out.add_geometry(cable,node_name="cable-2",geom_name="cable-2")
    blob=out.export(file_type="glb")
    mesh=trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False).to_mesh()
    if not np.array_equal(mesh.triangles,cable.triangles):
        raise ValueError("World triangles changed")
    if contacts(mesh.triangles,.085,.7701) or not contacts(mesh.triangles,.085,.7699):
        raise ValueError("Unexpected contact control")
    return blob,dict(source_sha256=digest,sha256=hashlib.sha256(blob).hexdigest(),
                     faces=len(mesh.faces),bounds_mm=(mesh.bounds*1000).tolist())


if __name__=="__main__":
    payload,info=prepare()
    with (ROOT/"cable-sweep-001.glb").open("xb") as stream:
        stream.write(payload)
    print(json.dumps(info,indent=2))
