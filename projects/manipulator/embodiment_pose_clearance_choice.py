"""Compare three base heights at the previously identified critical fixed-orientation knot."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_pose_clearance_witness as replay

WITNESS = ("embodiment-pose-clearance-witness-v1.json","21601b33c87e64fdb4cabf0171ebd928e4b46104786c6582a59b4046759f297f")
HEIGHTS = (144.415283203125,144.465283203125,150.)


def study():
    cad = replay.transition.stock.cad
    prior = cad.previous.route.design.prior
    bc = prior.clone.bc
    witness = prior.load(*WITNESS)
    bound = prior.load(*replay.SOURCE)
    route_file = replay.transition.stock.ROUTE
    route = prior.load(*route_file)
    if witness["bound_archive_sha256"]!=replay.SOURCE[1] or witness["pose_route_file_sha256"]!=route_file[1]:
        raise ValueError("Witness source mismatch")
    case, = [c for c in route["cases"] if c["forearm_change_m"]==witness["forearm_change_m"]]
    knot, = [r for r in case["rows"] if r["pose_target_id"]==witness["pose_target_id"]]
    q = knot["solution"]["q_rad"]
    if bc._digest(q)!=witness["q_sha256"] or list(cad.PAIR)!=witness["pair"] or case["forearm_change_m"]!=0:
        raise ValueError("Critical pair or pose mismatch")
    kernel = cad.require_kernel()
    if kernel.name!="build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    source_bounds = {}
    for t in bound["trials"]:
        c, = [c for c in t["cases"] if c["forearm_change_m"]==0]
        row, = [r for r in c["checks"] if r["pose_target_id"]==witness["pose_target_id"] and r["pair"]==witness["pair"]]
        if row["q_sha256"]!=witness["q_sha256"]:
            raise ValueError("Mismatched tolerance-bound pose")
        source_bounds[t["height_mm"]] = c["design_sha256"],row
    allowance = bound["height_tolerance_mm"]/2 + 2*bound["per_body_radial_mm"]
    req = bound["required_gap_mm"]
    failed = [w for w in witness["cases"] if not w["within_gap_requirement"]]
    results = []
    for h in HEIGHTS:
        arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
            raise ValueError("Parent geometry mismatch")
        base = arm.link("base_column")
        base.genome.section.outer_height_m=h/1000
        sha=bc._digest(arm.model_dump(mode="json"))
        if h in source_bounds:
            archived_sha,r=source_bounds[h]
            if archived_sha!=sha:
                raise ValueError("Source design mismatch")
            gap=r["nominal_gap_mm"]
            origin="archived_cad"
        else:
            frames=forward_kinematics(arm,q).link_transforms
            solids=[]
            for name in cad.PAIR:
                link=arm.link(name)
                sec=link.genome.section
                shape=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,
                                      kernel,link_frame=True)
                solids.append(cad._place(shape,frames[name],kernel))
            measured=cad.measure(*solids)
            gap=measured["distance_mm"]
            origin="new_cad"
        lower=max(0.,math.nextafter(gap-bound["rounding_allowance_mm"]-allowance,-math.inf))
        violations=failed if h==HEIGHTS[0] else []
        sufficient=lower>=req
        if h in source_bounds and lower!=r["gap_lower_bound_mm"]:
            raise ValueError("Published bound differs")
        if sufficient and violations:
            raise ValueError("Sufficiency conflicts with observed violation")
        results.append(dict(height_mm=h,design_sha256=sha,base_stock_mass_kg=base.mass_kg(2700.),
                            nominal_source=origin,nominal_gap_mm=gap,nominal_pass=gap>=req,
                            gap_lower_bound_mm=lower,sufficient=sufficient,witnessed_failures=violations,
                            verdict="witnessed_requirement_violation" if violations else
                                    ("sufficient_bound" if sufficient else "unresolved")))
    return dict(schema="daedalus.pose_clearance_choice.v1",sources=dict([WITNESS,replay.SOURCE,route_file]),
                pose_target_id=witness["pose_target_id"],q_sha256=witness["q_sha256"],pair=witness["pair"],
                required_gap_mm=req,height_tolerance_mm=bound["height_tolerance_mm"],
                per_body_radial_mm=bound["per_body_radial_mm"],rounding_allowance_mm=bound["rounding_allowance_mm"],
                candidates=results,scope="One nominal-forearm third knot and base/forearm pair only. "
                "Centered height variation, fixed link frames, independent Euclidean stock-envelope allowances. "
                "No other-pair, motion, material, physical or global design verdict.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
