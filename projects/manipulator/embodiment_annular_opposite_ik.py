"""Static position IK and sampled stock clearance for the sealed opposite sector."""
import json
import math
from itertools import combinations

from . import embodiment_annular_task_transfer as transfer

w = transfer.data.w
SOURCE = ("embodiment-annular-task-transfer-v1.json",
          "977c7120711b7f14976567fa41a6e5c468492c4b80109c64a690533b5c109f11")
SEAL = "10a7acfd5ece394aed1ef351c80c788d6fad115a0368ad78fb5a21cc513ab25b"
FRACTIONS = (0., .25, .5, .75, 1.)


def clearance(pairs, expected):
    keys = {tuple(sorted(p["pair"])) for p in pairs}
    return (keys == expected and len(pairs) == len(expected)
            and all(p["status"] == "positive_gap" and math.isfinite(p["distance_mm"])
                    and p["distance_mm"] > 0 for p in pairs))


def sequence(goals, release, solve, sample):
    seed, previous = release["reference_q_rad"], release["q_rad"]
    rows = []
    for number, goal in enumerate(goals, 1):
        row = dict(knot=number, goal_m=goal, seed_q_rad=seed, connection_start_q_rad=previous,
                   ik=None, samples=None, status="blocked_predecessor")
        rows.append(row)
        if seed is None:
            continue
        ik = solve(goal, seed)
        row["ik"] = ik
        target = ik["retarget_q_rad"]
        if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
            row["status"] = "ik_failed"
            seed = previous = None
            continue
        rowsamples = []
        for f in FRACTIONS:
            q = (previous if f == 0 else target if f == 1 else
                 [a + f * (b-a) for a,b in zip(previous, target, strict=True)])
            rowsamples.append(dict(fraction=f, q_rad=q, **sample(q)))
        row["samples"] = rowsamples
        eligible = all(s["joint_limits"] and s["stock_pass"] for s in rowsamples)
        row["status"] = "static_pass" if eligible else "static_failed"
        seed = previous = target if eligible else None
    return rows


def report(root=w.io.ROOT):
    arc_ref = w.route.prior.previous.returning.ARC
    registered, arc = [w.io.read(root,*ref) for ref in (SOURCE,arc_ref)]
    plan = registered["registration"]
    donor = arc["cases"]["145.462_mm"]["start"]
    if (w.io.digest(plan) != SEAL or registered["registration_sha256"] != SEAL
            or w.io.digest(donor) != plan["release_sha256"] or registered["sources"][arc_ref[0]] != arc_ref[1]):
        raise ValueError("Incompatible registration, route, or release")
    arms = w.arc.arms
    nominal = arms.io.pinned(arms.loaded.source.AK70)
    dowel = arms.loaded.enc.cam.seq.prior.static.dowel
    geometry, bc = dowel.sim.source.transfer.wall, dowel.sim.source.radial.bc
    arm = geometry.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), nominal["plan"]["section_mm"])
    if geometry.properties(arm)["design_sha256"] != plan["design"]["arm_sha256"]:
        raise ValueError("Changed arm")
    adjacent = {tuple(sorted((j.parent,j.child))) for j in arm.joints if j.parent is not None}
    expected = {tuple(sorted(p)) for p in combinations((k.name for k in arm.links),2)} - adjacent
    if len(expected) != 10:
        raise ValueError("Changed stock pair roster")
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    def sample(q):
        pairs = stock(dict(tick=0,q_rad=q))["pairs"]
        return dict(joint_limits=bool(arm.within_limits(q,tol=0.)), stock_pass=clearance(pairs,expected),
                    stock_pairs=pairs)
    def solve(goal,seed):
        return bc.solve_position(arm,goal,seed,.0001,[4.]*6,70,2700.)
    rows = sequence(plan["xyz_boundaries_m"][1:], donor, solve, sample)
    return dict(schema="daedalus.annular-opposite-ik.v1", sources=dict([SOURCE,arc_ref,arms.loaded.source.AK70]),
                registration_sha256=SEAL, release_sha256=plan["release_sha256"], design=plan["design"],
                solver=dict(position_tolerance_m=.0001,iterations_per_seed=70,stock_fractions=FRACTIONS,
                            first_seed="archived achieved station state's reference", next_seed="preceding passed IK target"),
                rows=rows, all_static_pass=all(r["status"]=="static_pass" for r in rows), dynamic_outcome=None,
                scope="Four forward knots. Stock samples lie on joint-linear interpolants from achieved station q "
                      "and then successive IK endpoints. IK helper torque fields are unloaded diagnostics. "
                      "Spring loading, continuous clearance, return, timing and sensor selection remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
