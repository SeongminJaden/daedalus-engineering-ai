"""Paired copied-posture and per-length position IK at two fixture-defined point targets."""
import math

from core.assembly import forward_kinematics
import numpy as np

from . import embodiment_light_guide_wall_variation as source
from .embodiment_detour_loaded_gravity import static_at

io, sim = source.io, source.sim
TASK = dict(family="two_bore_dowel_depth_gauge", frame="fixed robot base", origin_mm=[456, 184, 37],
            offsets_mm=[[0, 0, 0], [-11, 12, 8]], mode="independent marks from common joint seed",
            ik_tolerance_m=.0001, iterations_per_seed=70, density_kg_m3=2700.)
LENGTHS = (("short", -.02), ("nominal", 0.))


def endpoint(arm, props, stock, q, goal, mass, ref):
    actual = forward_kinematics(arm, q).tool_position().tolist()
    elbow, = [i for i, joint in enumerate(arm.actuated_joints()) if joint.child == "forearm"]
    demand = static_at(arm, props["beam"], elbow, np.asarray(q), ref["payload_kg"])
    pairs = stock(dict(tick=0, q_rad=q))["pairs"]
    checks = dict(position=math.dist(actual, goal) <= TASK["ik_tolerance_m"],
                  travel=bool(arm.within_limits(q, tol=0.)), mass=mass <= ref["caps"]["mass_kg"],
                  holding=demand["torque_nm"] <= ref["caps"]["requested_torque_nm"],
                  stress=demand["stress_pa"] <= ref["caps"]["stress_pa"],
                  displacement=demand["displacement_m"] <= ref["limits"]["displacement_limit_m"],
                  nonadjacent_stock=len(pairs) == 10 and all(p["status"] == "positive_gap" for p in pairs))
    return dict(q_rad=q, tcp_m=actual, error_m=math.dist(actual, goal), load=demand, stock_pairs=pairs,
                checks=checks, eligible=all(checks.values()))


def audit():
    ref = io.pinned(source.NOMINAL)
    start = ref["release"]
    seed = start["q_rad"]
    if not ref["route_passed"] or any(start[k] != ref["commissioning"]["hold"]["trace"][-1][k] for k in start):
        raise ValueError("Unverified achieved donor release")
    fixture = io.pinned(source.base.adapter.EVALUATION)
    sealed = io.pinned(source.base.ADAPTER)
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k: io.pinned((k, v)) for k, v in face["sources"].items()}
    bank = source.parent.prior.exclusion_bank(docs, matched, trained, face, fixture)
    previous_goals = list(bank[0]) + [leg["goal_m"] for leg in ref["legs"]]
    train = trained["train_rows"] + sealed["model"]["body"]["synthetic_equivalents"]
    goals = [[(o + d)/1000 for o, d in zip(TASK["origin_mm"], offset, strict=True)] for offset in TASK["offsets_mm"]]
    task_seal = io.digest([TASK, goals, source.NOMINAL, seed, LENGTHS, ref["caps"], ref["limits"]])
    spacing = [dict(historical_m=min(math.dist(g, p) for p in previous_goals),
                    training_m=min(math.dist(g, r["goal_m"]) for r in train)) for g in goals]
    if any(s["historical_m"] <= math.sqrt(3)*1e-12 or s["training_m"] < sim.cube.SPACING_M for s in spacing):
        raise ValueError("Authored goal overlaps registered historical or training controls")
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    cases = []
    copied = []
    for name, change in LENGTHS:
        donor = bc._changed_forearm_length(bc.build_arm(), change)
        arm = geo.section_arm(donor, tuple(ref["section_mm"]))
        props = geo.properties(arm)
        if name == "short" and props != ref["properties"]:
            raise ValueError("Short arm differs from recorded design")
        mass = ref["identity"]["mass_kg"] + (props["beam"]["mass_kg"] - ref["properties"]["beam"]["mass_kg"])
        stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        rows = []
        for i, goal in enumerate(goals):
            ik = bc.solve_position(arm, goal, seed, TASK["ik_tolerance_m"], [4.]*6,
                                   TASK["iterations_per_seed"], TASK["density_kg_m3"])
            reached = ik["position_status"] == "reached" and ik["within_joint_limits"]
            own = endpoint(arm, props, stock, ik["retarget_q_rad"], goal, mass, ref) if reached else None
            if name == "short":
                copied.append(ik["retarget_q_rad"] if reached else None)
                copy = own
            else:
                copy = endpoint(arm, props, stock, copied[i], goal, mass, ref) if copied[i] is not None else None
            rows.append(dict(mark=i+1, goal_m=goal, solver=ik, retargeted=own, copied_short=copy))
        cases.append(dict(length_case=name, design_sha256=props["design_sha256"], modeled_mass_kg=mass,
                          seed_tcp_m=forward_kinematics(arm, seed).tool_position().tolist(),
                          forearm_length_m=props["beam"]["length_m"], rows=rows))
    return dict(schema="daedalus.dowel_gauge_retarget.v1", task=TASK, task_seal=task_seal, source_sha256=dict([
                    source.NOMINAL, source.base.adapter.EVALUATION, source.base.ADAPTER]), goals_m=goals, spacing=spacing,
                history_sha256=fixture["bank_sha256"], seed_rad=seed, release_sha256=io.digest(start),
                caps=ref["caps"], displacement_limit_m=ref["limits"]["displacement_limit_m"], payload_kg=ref["payload_kg"],
                eligible_retargeted_lengths=[c["length_case"] for c in cases if all(
                    r["retargeted"] and r["retargeted"]["eligible"] for r in c["rows"])],
                cases=cases, scope="Authored position targets in base frame; same joint seed prescribed to nominal arm. "
                "Static loaded endpoint estimates; approach, dynamics, bore orientation and contact unassessed.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
