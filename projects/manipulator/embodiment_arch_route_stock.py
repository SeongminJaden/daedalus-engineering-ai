"""Screen exact hollow-link solids at the carried arch route's seed and each joint update."""
import json
from core.assembly import forward_kinematics
from . import embodiment_independent_stock_contact as cad
from . import embodiment_arch_tcp_step_budget as local

SOURCE = ("embodiment-arch-tcp-route-budget-v1.json",
          "18c488887e4306d501be6fc71d18d8c29eb620903d99830eabac63dc081d4fc0")


def sampled_states(row):
    first = row["sites"][0]["seed_rad"]
    q = first
    yield None, 0, first, None
    for i, site in enumerate(row["sites"]):
        if site["trial"] is None:
            if site["status"] != "unattempted_after_timeout" or q is not None:
                raise ValueError("Unexpected missing site")
            continue
        if q is None or site["seed_rad"] != q:
            raise ValueError("Discontinuous archived route")
        for j, update in enumerate(site["trial"]["updates"], 1):
            q = update["q_after_rad"]
            yield i, j, q, update["achieved_m"]
        if not site["trial"]["passed"]:
            q = None


def study():
    fixed = local.base.fixed
    src = fixed.load(*SOURCE)
    kernel = cad.require_kernel()
    if kernel.name != "build123d":
        raise ValueError("Requires build123d/OpenCascade")
    poses = {}
    routes = []
    for row in src["rows"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), row["forearm_change_m"])
        arm.tool_offset_m += src["extension_local_x_m"]
        design = fixed.bc._digest(arm.model_dump(mode="json"))
        if design != row["design_sha256"]:
            raise ValueError("Extended-TCP design differs")
        solids = {}
        for joint in arm.ordered_joints():
            link = arm.link(joint.child)
            sec = link.genome.section
            solids[joint.child] = cad.build_solid(link.length_m, sec.outer_width_m, sec.outer_height_m,
                                                   sec.wall_thickness_m, kernel, link_frame=True)
        handles = []
        for site, update, q, expected in sampled_states(row):
            pose = forward_kinematics(arm, q)
            if expected is not None and pose.tool_position().tolist() != expected:
                raise ValueError("TCP position differs")
            handle = fixed.bc._digest([design, q])
            if handle not in poses:
                placed = {n:cad._place(s,pose.link_transforms[n],kernel) for n,s in solids.items()}
                pairs = [dict(pair=[a,b], **cad.measure(placed[a],placed[b]))
                         for i,a in enumerate(placed) for b in list(placed)[i+2:]]
                poses[handle] = dict(design_sha256=design, q_rad=q, pairs=pairs)
            handles.append(dict(site=site, update=update, pose_id=handle))
        routes.append(dict(pair_id=row["pair_id"], mode=row["mode"], task_id=row["task"]["task_id"],
                           design_sha256=design, waypoint_status=[s["status"] for s in row["sites"]], states=handles))
    return dict(schema="daedalus.arch_route_stock.v1", source_sha256=SOURCE[1], poses=poses, routes=routes,
                scope="OpenCascade distance and common material volume for nonadjacent hollow link blanks at "
                      "archived seed and post-update poses. Overlap cutoff 1e-6 mm3 and positive-gap cutoff "
                      "1e-6 mm. No swept volumes, adjacent joints, mounting solids, fixtures, tool or hardware.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
