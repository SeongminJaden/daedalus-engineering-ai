"""Refine the observed joint full-pose-knot clearance verdict over an anchored height interval."""
import json
from core.assembly import forward_kinematics
from . import embodiment_pose_route_stock as stock

SOURCE = ("embodiment-pose-route-stock-v1.json","4e85f547c9b28346c2b3d1ef394ddcaff8ca7d8f4d2acfa130e2ef5f92f86601")
LOW, HIGH = 144.140625, 150.
LIMIT_MM = 1.


def study():
    cad = stock.cad
    prior = cad.previous.route.design.prior
    bc = prior.clone.bc
    baseline,route = prior.load(*SOURCE),prior.load(*stock.ROUTE)
    if baseline["pose_route_sha256"]!=stock.ROUTE[1] or baseline["ordered_pose_route_sha256"]!=route["ordered_pose_route_sha256"]:
        raise ValueError("Source route mismatch")
    kernel=cad.require_kernel()
    if kernel.name!="build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    setups=[]
    for c in route["cases"]:
        arm=bc._changed_forearm_length(bc.build_arm(), c["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json"))!=c["design_sha256"]:
            raise ValueError("Design mismatch")
        anchors={x["base_height_mm"]:x for x in baseline["cases"] if x["parent_design_sha256"]==c["design_sha256"]}
        if anchors.keys()!={LOW,HIGH}:
            raise ValueError("Both baseline heights required")
        fixed={}
        for joint in arm.ordered_joints()[1:]:
            link=arm.link(joint.child)
            sec=link.genome.section
            fixed[link.name]=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,kernel,link_frame=True)
        poses=[]
        for i,knot in enumerate(c["rows"]):
            q=knot["solution"]["q_rad"]
            fk=forward_kinematics(arm,q)
            rows={h:a["knots"][i] for h,a in anchors.items()}
            if any(r["q_sha256"]!=bc._digest(q) or r["pose_target_id"]!=knot["pose_target_id"] for r in rows.values()):
                raise ValueError("Anchor pose mismatch")
            poses.append((fk.link_transforms["base_column"],{n:cad._place(s,fk.link_transforms[n],kernel) for n,s in fixed.items()},rows))
        setups.append((arm,c["forearm_change_m"],anchors,poses))

    def evaluate(height):
        cases=[]
        for original,delta,anchors,poses in setups:
            arm=original.model_copy(deep=True)
            link=arm.link("base_column")
            sec=link.genome.section
            sec.outer_height_m=height/1000
            sha=bc._digest(arm.model_dump(mode="json"))
            if height in anchors and sha!=anchors[height]["design_sha256"]:
                raise ValueError("Anchor design mismatch")
            solid=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,kernel,link_frame=True)
            checks=[]
            for frame,others,rows in poses:
                base=cad._place(solid,frame,kernel)
                for old,high in zip(rows[LOW]["pairs"],rows[HIGH]["pairs"],strict=True):
                    pair=old["pair"]
                    if pair!=high["pair"] or ("base_column" not in pair and old!=high):
                        raise ValueError("Invariant witness mismatch")
                    if height in anchors:
                        measured=old if height==LOW else high
                    elif "base_column" not in pair:
                        measured=old
                    else:
                        measured=dict(pair=pair,**cad.measure(base,others[pair[1]]))
                    passed=(measured["status"]=="positive_gap" and measured["common_volume_mm3"]==0 and
                            measured["distance_mm"]>=LIMIT_MM)
                    checks.append(dict(pose_target_id=rows[LOW]["pose_target_id"],q_sha256=rows[LOW]["q_sha256"],
                                       passes=passed,**measured))
            cases.append(dict(forearm_change_m=delta,design_sha256=sha,base_mass_kg=link.mass_kg(2700.),
                              passed_count=sum(r["passes"] for r in checks),checks=checks))
        return dict(height_mm=height,cases=cases,passes=all(c["passed_count"]==30 for c in cases))

    low,high=LOW,HIGH
    trials=[evaluate(low),evaluate(high)]
    if trials[0]["passes"] or not trials[1]["passes"]:
        raise ValueError("Expected opposite joint verdicts at anchors")
    while high-low>.05:
        mid=(low+high)/2
        trial=evaluate(mid)
        trials.append(trial)
        if trial["passes"]:
            high=mid
        else:
            low=mid
    return dict(schema="daedalus.pose_height_transition.v1",source_sha256=SOURCE[1],pose_route_file_sha256=stock.ROUTE[1],
                ordered_pose_route_sha256=route["ordered_pose_route_sha256"],required_gap_mm=LIMIT_MM,
                observed_fail_mm=low,observed_pass_mm=high,trials=trials,
                scope="Local sampled height transition for a shared base design at three frozen full-pose knots per arm. "
                      "Short-only minimum below the passing lower anchor is unassessed. No monotonicity, between-knot "
                      "clearance, material suitability or assembly qualification inferred.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
