"""Measure actual material intersection of two modeled hollow stock solids at route endpoint poses."""
import json
import math
from core.assembly import forward_kinematics
from geometry.cad_export.assembly import _place
from geometry.cad_export.hollow_rect import build_solid
from geometry.cad_export.kernel import require_kernel
from . import embodiment_independent_route_clearance as previous

SOURCE = ("embodiment-independent-route-clearance-v1.json", "750fc14de8e3837955049942b91f352027a889acf7a5d1b5f534bed855840477")
PAIR = ("base_column","forearm")


def measure(first, second):
    """OpenCascade distance in mm; signed material evidence from common solid volume in mm³."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    a,b = first.wrapped,second.wrapped
    common = BRepAlgoAPI_Common(a,b)
    dist = BRepExtrema_DistShapeShape(a,b)
    if not common.IsDone() or common.Shape().IsNull() or not dist.IsDone():
        raise RuntimeError("Stock B-rep measurement did not complete")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(common.Shape(),props)
    vol, gap = props.Mass(),dist.Value()
    if not math.isfinite(vol) or not math.isfinite(gap) or vol < -1e-6 or gap < 0:
        raise ValueError("Invalid CAD measurement")
    return dict(common_volume_mm3=round(vol,8),distance_mm=round(gap,8),
                status="positive_material_overlap" if vol>1e-6 else
                ("positive_gap" if gap>1e-6 else "touch_or_unresolved"))


def study():
    source = previous.route.design.prior.load(*SOURCE)
    bc = previous.route.design.prior.clone.bc
    kernel = require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("This B-rep comparison requires build123d/OpenCascade")
    cases = []
    for case in source["cases"]:
        arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json")) != case["design_sha256"]:
            raise ValueError("Design hash mismatch")
        solids = {}
        sections = {}
        for n in PAIR:
            link = arm.link(n)
            sec = link.genome.section
            if [link.length_m,sec.outer_height_m,sec.outer_width_m] != case["link_size_local_xyz_m"][n]:
                raise ValueError("Source box differs from modeled section")
            sections[n] = dict(length_m=link.length_m,**sec.model_dump(mode="json"))
            solids[n] = build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,
                                    kernel,link_frame=True)
        rows = []
        for segment in case["segments"]:
            b, = [w for w in segment["bounds"] if tuple(w["pair"])==PAIR]
            if b["endpoint_status_counts"]!={"envelope_overlap":2}:
                raise ValueError("Archived overlap witness changed")
            if not rows:
                poses = [("route_start",b["start_q_rad"]), (segment["target_id"],b["end_q_rad"])]
            else:
                if rows[-1]["q_rad"] != b["start_q_rad"]:
                    raise ValueError("Discontinuous endpoint trace")
                poses = [(segment["target_id"],b["end_q_rad"])]
            for label,q in poses:
                transforms = forward_kinematics(arm,q).link_transforms
                placed = [_place(solids[n],transforms[n],kernel) for n in PAIR]
                rows.append(dict(endpoint=label,q_rad=q,**measure(*placed)))
        cases.append(dict(design_sha256=case["design_sha256"],forearm_change_m=case["forearm_change_m"],
                          sections=sections,endpoints=rows))
    return dict(schema="daedalus.independent_stock_contact.v1",source_sha256=SOURCE[1],
                route_file_sha256=source["route_file_sha256"],ordered_route_sha256=source["ordered_route_sha256"],
                pair=PAIR,cases=cases,scope="Hollow rectangular stock oriented along each recorded link-local +X. "
                "Distinct endpoints only, with modeled cavities and flat ends. Actual base mount/vertical pedestal, "
                "attachments, tolerances, deformations and intermediate intersection volumes unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
