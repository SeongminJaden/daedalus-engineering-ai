"""Hold pin commands fixed while replacing replicated stock with native source triangles."""
import json
import numpy as np

from scripts.select_clearance_mesh import minimum_radius
from scripts.workcell_ring_center import CONTACT_SHA256, approach, load, planes, read

PARENT = "b26e0f3eff856bd4ce3a1955aab28167364e097ff83612b76dd5fa22c83b1b4d"


def study():
    ref = json.loads(read("workcell-visual-reference-400.json", PARENT))
    case, = ref["failures"]
    rings = json.loads(read("workcell-ring-center-400.json",ref["rings_sha256"]))
    contacts = json.loads(read("workcell-bore-contacts-v1.json",CONTACT_SHA256))
    source = load(read("complex-workcell-001.glb",rings["source_sha256"]))
    layer = load(read("workcell-bushing-collision-v1.glb",contacts["collision_sha256"]))
    prototype = next(iter(layer.geometry.values()))
    origin,_,_ = planes(prototype)
    rows = []
    for name, offset, prior in zip(case["sites"],case["offsets_m"],case["gaps_um"],strict=True):
        matrix,_ = layer.graph[name]
        if not np.array_equal(matrix[:3,:3],np.eye(3)):
            raise ValueError("Expected a translated prototype")
        shift = matrix[:3,3]
        command = origin + shift[[0,2]] + offset
        mesh = source.geometry[name]
        if not np.array_equal(mesh.faces,prototype.faces):
            raise ValueError("No vertex correspondence")
        bound = float(np.linalg.norm(mesh.vertices-(prototype.vertices+shift),axis=1).max()*1e6)
        centre,normal,support = planes(mesh)
        local = command-centre
        gap = float((minimum_radius(mesh.triangles[:,:,[0,2]]-command)-.00998)*1e6)
        facet = float((min(support-normal@local)-.00998)*1e6)
        bracket = approach(mesh,local)
        if (gap>0)!=(bracket is None) or abs(gap-facet)>1e-7 or abs(gap-prior)>bound+1e-7:
            raise ValueError("Inconsistent source geometry or command")
        rows.append(dict(name=name,command_xz_m=command.tolist(),prototype_um=prior,native_um=gap,
                         change_um=gap-prior,max_vertex_shift_um=bound,contact_mm=bracket,
                         decision_changed=(gap>0)!=(prior>0)))
    return dict(schema="daedalus.workcell_instance_precision.v1",parent_sha256=PARENT,
                source_sha256=rings["source_sha256"],collision_sha256=contacts["collision_sha256"],
                rows=rows, scope="Fixed 19.960 mm vertical pin at nine tray-2 world coordinates. "
                "Native source triangles compared with the translated collision prototype. "
                "No manufacturing tolerance, tracking error or hardware measurement.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
