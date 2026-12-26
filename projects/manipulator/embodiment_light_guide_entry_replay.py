"""One fixed-duration closed-loop entry from the commissioned light-guide drive release."""
import math

from . import embodiment_light_guide_axial_adapter as adapter

ADAPTER=("embodiment-light-guide-axial-adapter-v1.json",
         "8edf5306373a4129e129553c42c622b2495e988fb5d15498d6ddbfe01235821c")
STATE=("q_rad","qd_rad_s","reference_q_rad")
GATES={"completed","unclipped","stock","tracking","stress_pa","displacement_m"}


def disposition(run,start,identity,caps):
    if run is None:
        return dict(status="blocked_before_execution",budget_margins=None,handoff=None)
    trace=run["trace"]
    if (not trace or any(trace[0][k]!=start[k] for k in STATE)
        or adapter.io.digest(trace)!=run["trace_sha256"] or set(run["checks"])!=GATES
        or (run["checks"]["completed"] and (len(trace)!=17 or trace[-1]["tick"]!=16))
        or run["plant_inertia_kg_m2"]!=identity["inertia_kg_m2"] or run["controller_inertia_kg_m2"]!=identity["inertia_kg_m2"]):
        raise ValueError("Different release, rotor model, clock or trace")
    margins=dict(mass_kg=caps["mass_kg"]-identity["mass_kg"],requested_torque_nm=caps["requested_torque_nm"]-run["peak_requested_nm"],
                 stress_pa=caps["stress_pa"]-run["stress_pa"])
    passed=all(v is True for v in run["checks"].values()) and all(math.isfinite(v) and v>=0 for v in margins.values())
    return dict(status="passed" if passed else "failed",budget_margins=margins,
                handoff={k:trace[-1][k] for k in STATE} if passed else None)


def audit():
    from . import embodiment_bayonet_socket_transfer as sim
    from core.assembly import forward_kinematics

    sealed=adapter.io.pinned(ADAPTER)
    fixture=adapter.io.pinned(adapter.EVALUATION)
    donor=adapter.io.pinned(adapter.fixture.BAYONET)
    ident=fixture["identity"]
    case=donor["task"]["cases"][ident["drive"]]
    start=case["modes"]["adapted"]["legs"][0]["start"]
    bc=sim.source.radial.bc
    arm=sim.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.5))
    tool=forward_kinematics(arm,start["q_rad"]).tool_position().tolist()
    protocol=fixture["protocol"]
    goal=[v/1000 for v in protocol["goals_mm"][0]]
    if (sealed["sources"].get(adapter.EVALUATION[0])!=adapter.EVALUATION[1] or sealed["candidate"]!=fixture["candidate"]
        or sealed["model"]["body"]["parent_sha256"]!=ident["policy_sha256"] or sealed["goal_m"]!=goal
        or sealed["fixture_seal"]!=fixture["prequery_seal_sha256"] or sealed["release_sha256"]!=adapter.io.digest(start)
        or case["identity"]!=ident or sim.source.transfer.wall.properties(arm)["design_sha256"]!=ident["arm_sha256"]
        or tool!=fixture["tool_start_m"] or sim.rail.edge.prior.transfer.loaded.MASS!=protocol["payload_kg"]
        or (protocol["control_hz"],protocol["plant_hz"],protocol["deadlines_s"])!=(32,256,[.5,1.])):
        raise ValueError("Incompatible fixture or release lineage")
    decision=adapter.query(sealed["model"],fixture["entry"]["decision"],tool,goal,sim.cube.SPACING_M)
    if decision!=sealed["adapted"]:
        raise ValueError("Frozen decision could not be reproduced")
    measure=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    entry=sim.rail.edge.execute(arm,start,goal,decision,measure,ident["inertia_kg_m2"],donor["limits"])
    result=disposition(entry["run"],start,ident,fixture["caps"])
    handoff=result["handoff"]
    return dict(schema="daedalus.light_guide_entry_replay.v1",sources=dict([ADAPTER,adapter.EVALUATION,adapter.fixture.BAYONET]),
                model_sha256=sealed["model"]["sha256"],fixture_seal=sealed["fixture_seal"],identity=ident,
                payload_kg=protocol["payload_kg"],rates_hz=[32,256],deadline_s=.5,goal_m=goal,start=start,
                decision=decision,original_abstention=sealed["original"],caps=fixture["caps"],limits=donor["limits"],
                entry=entry,result=result,witness=dict(status="ready_for_later_query" if handoff else "blocked_by_entry",
                       start_sha256=adapter.io.digest(handoff) if handoff else None,decision=None,physical=None),
                scope="Synthetic entry replay on reused fixture; no optical sensing or second-mark execution.")


if __name__=="__main__":
    print(adapter.io.io.prior.encoded(audit()),end="")
