"""Nonadjacent hollow-stock contact at frozen full-pose IK knots for two base and arm sizes."""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from . import embodiment_independent_stock_contact as cad
from .embodiment_clone_timed_base_transfer import BASES

ROUTE = ("embodiment-independent-pose-route-v1.json","ff2f5e83b6085392896c1b89be5f6965004b8773bd42f995b5e22671283dfaff")


def study():
    prior = cad.previous.route.design.prior
    bc = prior.clone.bc
    route, bases = prior.load(*ROUTE), prior.load(*BASES)
    kernel = cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    cases = []
    for case in route["cases"]:
        original = bc._changed_forearm_length(bc.build_arm(),case["forearm_change_m"])
        sha = bc._digest(original.model_dump(mode="json"))
        if sha != case["design_sha256"]:
            raise ValueError("Archived route design mismatch")
        catalog, = [c for c in bases["cases"] if c["parent_design_sha256"]==sha]
        for prop in catalog["base_properties"]:
            arm = original.model_copy(deep=True)
            arm.link("base_column").genome.section.outer_height_m = prop["height_mm"]/1000
            if bc._digest(arm.model_dump(mode="json")) != prop["design_sha256"]:
                raise ValueError("Base variant mismatch")
            names = [j.child for j in arm.ordered_joints()]
            solids = {}
            for name in names:
                link = arm.link(name)
                s = link.genome.section
                solids[name] = cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True)
            rows = []
            for knot in case["rows"]:
                row = dict(pose_target_id=knot["pose_target_id"], source_status=knot["status"],pairs=None)
                rows.append(row)
                if knot["status"]!="accepted":
                    continue
                q = knot["solution"]["q_rad"]
                fk = forward_kinematics(arm,q)
                ref = forward_kinematics(original,q)
                if (any(not np.array_equal(ref.link_transforms[n],fk.link_transforms[n]) for n in names) or
                        np.linalg.norm(fk.tool[:3,3]-knot["goal_m"])>route["position_tolerance_m"] or
                        Rotation.from_matrix(fk.tool[:3,:3].T@route["orientation_base"]).magnitude()>route["orientation_tolerance_rad"]):
                    raise ValueError("Full-pose knot or body frames differ")
                placed = {n:cad._place(solids[n],fk.link_transforms[n],kernel) for n in names}
                pairs = [dict(pair=[a,b],**cad.measure(placed[a],placed[b])) for k,a in enumerate(names) for b in names[k+2:]]
                row.update(q_sha256=bc._digest(q),pairs=pairs,all_separated=all(
                    p["status"]=="positive_gap" and p["common_volume_mm3"]==0 for p in pairs))
            cases.append(dict(parent_design_sha256=sha,design_sha256=prop["design_sha256"],base_height_mm=prop["height_mm"],
                              forearm_change_m=case["forearm_change_m"],excluded_control=case["excluded_control"],knots=rows))
    return dict(schema="daedalus.pose_route_stock.v1",pose_route_sha256=ROUTE[1],base_archive_sha256=BASES[1],
                ordered_pose_route_sha256=route["ordered_pose_route_sha256"],cases=cases,
                scope="Nonadjacent hollow link stock at accepted fixed-orientation knots only; link-local +X CAD axes. "
                      "No between-knot, adjacent-body, fixture, hardware or physical assembly clearance verdict.")


if __name__=="__main__":
    print(json.dumps(study(), indent=2,allow_nan=False))
