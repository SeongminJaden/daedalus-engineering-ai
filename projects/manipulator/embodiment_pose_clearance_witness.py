"""CAD replay of bounded height changes and opposing radial displacements at one unresolved knot."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_pose_height_transition as transition

SOURCE = ("embodiment-pose-clearance-tolerance-v1.json","eeaaf62ced9c1ba8158d997987340d4c5771a4a51b807f6a27e682aa4c3d0818")


def closest_direction(first,second):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    dist=BRepExtrema_DistShapeShape(first.wrapped,second.wrapped)
    if not dist.IsDone() or dist.NbSolution()<1 or dist.Value()<=0:
        raise ValueError("Positive resolved B-rep gap required for radial direction")
    p=np.array(dist.PointOnShape1(1).Coord())
    q=np.array(dist.PointOnShape2(1).Coord())
    length=np.linalg.norm(q-p)
    if not np.isclose(length,dist.Value(),rtol=0,atol=1e-7):
        raise ValueError("Closest-point distance mismatch")
    return (q-p)/length


def study():
    cad=transition.stock.cad
    prior=cad.previous.route.design.prior
    bc=prior.clone.bc
    bound=prior.load(*SOURCE)
    route=prior.load(*transition.stock.ROUTE)
    if bound["route_sha256"]!=route["ordered_pose_route_sha256"]:
        raise ValueError("Route mismatch")
    [(height,c,w)]=[(t["height_mm"],c,w) for t in bound["trials"] for c in t["cases"] for w in c["checks"]
                    if w["status"]=="unresolved_bound"]
    case,=[v for v in route["cases"] if v["forearm_change_m"]==c["forearm_change_m"]]
    knot,=[r for r in case["rows"] if r["pose_target_id"]==w["pose_target_id"]]
    q=knot["solution"]["q_rad"]
    if bc._digest(q)!=w["q_sha256"] or w["pair"]!=list(cad.PAIR):
        raise ValueError("Unresolved pose or pair mismatch")
    kernel=cad.require_kernel()
    if kernel.name!="build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    tol,r=bound["height_tolerance_mm"],bound["per_body_radial_mm"]
    rows=[]
    for dh in (0.,-tol,tol):
        arm=bc._changed_forearm_length(bc.build_arm(),case["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
            raise ValueError("Parent geometry mismatch")
        arm.link("base_column").genome.section.outer_height_m=(height+dh)/1000
        sha=bc._digest(arm.model_dump(mode="json"))
        if dh==0 and sha!=c["design_sha256"]:
            raise ValueError("Nominal stock mismatch")
        frames=forward_kinematics(arm,q).link_transforms
        solids=[]
        for n in cad.PAIR:
            link=arm.link(n)
            sec=link.genome.section
            solids.append(cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,
                                          sec.wall_thickness_m,kernel,link_frame=True))
        def placed(shifts_mm):
            objects=[]
            for n,solid,shift in zip(cad.PAIR,solids,shifts_mm,strict=True):
                frame=frames[n].copy()
                frame[:3,3]+=shift/1000
                objects.append(cad._place(solid,frame,kernel))
            return objects
        zero=np.zeros(3)
        clean=placed([zero,zero])
        direction=closest_direction(*clean)
        raw=cad.measure(*clean)
        if dh==0 and raw["distance_mm"]!=w["nominal_gap_mm"]:
            raise ValueError("Nominal CAD gap mismatch")
        for mag in (0.,r):
            shifts=(mag*direction,-mag*direction)
            measured=cad.measure(*placed(shifts)) if mag else raw
            if abs(measured["distance_mm"]-(raw["distance_mm"]-2*mag))>2e-7:
                raise ValueError("Radial displacement did not reproduce expected gap change")
            rows.append(dict(height_change_mm=dh,height_mm=height+dh,design_sha256=sha,per_body_shift_mm=mag,
                             signed_body_translations_base_mm=[s.tolist() for s in shifts],**measured,
                             above_archived_lower_bound=measured["distance_mm"]>=w["gap_lower_bound_mm"],
                             within_gap_requirement=measured["distance_mm"]>=bound["required_gap_mm"]))
    return dict(schema="daedalus.pose_clearance_witness.v1",bound_archive_sha256=SOURCE[1],
                pose_route_file_sha256=transition.stock.ROUTE[1],q_sha256=w["q_sha256"],pose_target_id=w["pose_target_id"],
                pair=w["pair"],forearm_change_m=c["forearm_change_m"],source_lower_bound_mm=w["gap_lower_bound_mm"],
                required_gap_mm=bound["required_gap_mm"],cases=rows,
                scope="Six CAD measurements at one archived pose. Rigid material shifts along the closest-point line "
                "are admissible within each radial envelope. They do not represent uniform dilation, new IK states "
                "or measured manufacturing errors. Other heights, pairs and motion untested.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
