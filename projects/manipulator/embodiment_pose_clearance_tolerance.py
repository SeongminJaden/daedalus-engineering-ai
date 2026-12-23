"""Sufficient per-pair clearance budgets for height and bounded stock-envelope deviations."""
import argparse
import json
import math

from . import embodiment_pose_height_transition as transition

SOURCE = ("embodiment-pose-height-transition-v1.json","22aed4a21b01726a7566ac3793eb7bbdb154cd0b0f43c18039c8672724764957")
ROUNDING_MM = .5e-8  # cad.measure publishes nearest 1e-8 mm


def evaluate(height_tol_mm, radial_mm):
    if any(not math.isfinite(x) or x < 0 for x in (height_tol_mm,radial_mm)):
        raise ValueError("Expected finite nonnegative tolerance bounds")
    load = transition.stock.cad.previous.route.design.prior.load
    source = load(*SOURCE)
    geometry_source = ("embodiment-independent-stock-contact-v1.json",
                       "7c917fc475caeb3e60bd1d71aef083d96b9b67cafbbd99b76601dc171f73b9f3")
    geometry = load(*geometry_source)
    walls = {c["sections"]["base_column"]["wall_thickness_m"]*1000 for c in geometry["cases"]}
    thickness_mm, = walls
    # This bound assumes a noncollapsed closed, concentric 5 mm-wall rectangular tube.
    if source["observed_fail_mm"]-height_tol_mm <= 2*thickness_mm:
        raise ValueError("Height tolerance exceeds the hollow-section domain")
    heights = {source["observed_fail_mm"],source["observed_pass_mm"],transition.HIGH}
    output = []
    for trial in source["trials"]:
        height=trial["height_mm"]
        if height not in heights:
            continue
        cases=[]
        for case in trial["cases"]:
            rows=[]
            for p in case["checks"]:
                # Map a top/bottom wall by translation ±dh/2; rescale the side-wall
                # y coordinate to the nominal side-wall span. Every point moves at
                # most |dh|/2. A separate outward offset of each solid costs r.
                loss=2*radial_mm + (height_tol_mm/2 if "base_column" in p["pair"] else 0.)
                lower=math.nextafter(max(0.,p["distance_mm"]-ROUNDING_MM-loss),-math.inf)
                lower=max(0.,lower)
                nominal=p["passes"]
                status=("nominal_violation" if not nominal else "sufficient_bound"
                        if lower>=source["required_gap_mm"] else "unresolved_bound")
                rows.append(dict(pair=p["pair"],pose_target_id=p["pose_target_id"],q_sha256=p["q_sha256"],
                                 nominal_gap_mm=p["distance_mm"],nominal_pass=nominal,perturbation_allowance_mm=loss,
                                 gap_lower_bound_mm=lower,status=status))
            cases.append(dict(forearm_change_m=case["forearm_change_m"],design_sha256=case["design_sha256"],
                              nominal_pass=all(r["nominal_pass"] for r in rows),
                              sufficient_for_all=all(r["status"]=="sufficient_bound" for r in rows),checks=rows))
        output.append(dict(height_mm=height,cases=cases))
    return dict(schema="daedalus.pose_clearance_tolerance.v1",source_sha256=SOURCE[1],
                geometry_source_sha256=geometry_source[1],base_wall_thickness_mm=thickness_mm,
                route_sha256=source["ordered_pose_route_sha256"],required_gap_mm=source["required_gap_mm"],
                height_tolerance_mm=height_tol_mm,per_body_radial_mm=radial_mm,rounding_allowance_mm=ROUNDING_MM,
                trials=output,scope="Conditional on nominal CAD distances. Base outer height varies symmetrically about its "
                "centerline with width, thickness, poses and joint frames fixed. Any manufactured stock material lies "
                "within a Euclidean radial allowance of that height-adjusted solid. Triangle inequality gives a "
                "sufficient lower bound; a shortfall does not establish interference. No distribution, measured "
                "tolerances, kernel accuracy certification or between-knot result.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height-tol-mm",type=float,required=True)
    parser.add_argument("--radial-mm",type=float,required=True)
    args=parser.parse_args()
    print(json.dumps(evaluate(args.height_tol_mm,args.radial_mm),indent=2,allow_nan=False))
