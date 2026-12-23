"""Continuous nonadjacent stock-box bounds for joint-linear interpolation of accepted route knots."""
import json
from . import embodiment_riser_interpolated_clearance as interpolated
from . import embodiment_independent_point_route as route

SOURCE = ("embodiment-independent-point-route-v1.json", "b620130053697016367b969a0c5862cf25627a725290b0a119f4d9c9be2d7e54")


def study():
    parent = route.design.prior.load(*SOURCE)
    bc = route.design.prior.clone.bc
    cases = []
    for c in parent["cases"]:
        arm = bc._changed_forearm_length(bc.build_arm(), c["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json")) != c["design_sha256"]:
            raise ValueError("Route design identity mismatch")
        links = [arm.link(j.child) for j in arm.ordered_joints()]
        sizes = {l.name:[l.length_m,l.genome.section.outer_height_m,l.genome.section.outer_width_m] for l in links}
        pairs = [dict(pair=[l.name,r.name]) for i,l in enumerate(links) for r in links[i+2:]]
        layout = dict(link_size_local_xyz_m=sizes,pairs=pairs)
        q = c["route_start_q_rad"]
        segments = []
        for r in c["rows"]:
            entry = dict(target_id=r["target_id"],route_status=r["status"],bounds=None,status="unassessed")
            segments.append(entry)
            if r["status"] != "accepted":
                q = None
                continue
            state = r["sequential"]
            if q is None or state["seed_q_rad"] != q:
                raise ValueError("Discontinuous route state")
            end = state["proposed_q_rad"]
            bounds = interpolated.scan(arm,[q,end],layout)
            endpoint = interpolated.sampled.scan(arm,[q,end],[0.,0.,0.])
            counts = {tuple(row["pair"]):row["status_counts"] for row in endpoint["pairs"]}
            for bound in bounds:
                bound["endpoint_status_counts"] = counts[tuple(bound["pair"])]
            status = "separated" if all(b["signed_lower_m"] > 0 for b in bounds) else "unresolved"
            if any(v.get("envelope_overlap",0) for v in counts.values()):
                status = "stock_boxes_intersect_at_endpoint"
            entry.update(bounds=bounds,status=status)
            q = end
        cases.append(dict(design_sha256=c["design_sha256"],forearm_change_m=c["forearm_change_m"],
                          link_size_local_xyz_m=sizes,segments=segments,excluded_control=c["excluded_control"]))
    return dict(schema="daedalus.independent_route_clearance.v1",route_file_sha256=SOURCE[1],
                ordered_route_sha256=parent["ordered_route_sha256"],dataset_sha256=parent["dataset_sha256"],cases=cases,
                scope="Continuous lower bounds for modeled nonadjacent link outer boxes along explicitly linear "
                      "unwrapped joint coordinates. Nonpositive bounds are inconclusive. Adjacent links, ground, "
                      "physical pedestal, fixtures, TCP attachments, cables, dynamics and tracking are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
