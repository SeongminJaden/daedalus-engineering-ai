"""Choose a per-command clock on two achieved dowel states before scoring one ceramic mark."""
from . import embodiment_cap_plunger_transfer
from . import embodiment_frame_ceramic_transfer as source
from . import embodiment_bayonet_wall_commission_retime as timing

CERAMIC=("embodiment-frame-ceramic-transfer-v1.json","2d6d63d744f20501a2c9012f7c547940bf156772200401b1274682e5072d50c9")
io=source.io
CLOCKS=(16,24)


def decision(rows):
    if [r["id"] for r in rows]!=["dowel_1","dowel_2"] or any(set(r["candidates"])!=set(CLOCKS) for r in rows):
        raise ValueError("Only the two registered development marks may select")
    feasible=[]
    for ticks in CLOCKS:
        scores=[r["candidates"][ticks] for r in rows]
        if all(s["passed"] for s in scores):
            feasible.append((max(s["torque_nm"] for s in scores),ticks))
    body=dict(development_sha256=io.digest(rows),deadline_s=.75,objective="minimum worst requested torque then shortest clock",
              feasible_ticks=[t for _,t in feasible],selected=min(feasible)[1] if feasible else None)
    return dict(body=body,sha256=io.digest(body))


def evaluate(w,goal,state,donor,arm,stock,prep,ticks):
    old=w["run"]
    if (not old or io.digest(old["trace"])!=old["trace_sha256"] or
            any(old["trace"][0][k]!=v for k,v in state.items()) or old["trace"][-1]["tick"]!=16
            or old["plant_inertia_kg_m2"]!=donor["identity"]["inertia_kg_m2"] or
            old["controller_inertia_kg_m2"]!=old["plant_inertia_kg_m2"]):
        raise ValueError("Unmatched donor trace or actuator")
    if ticks==16:
        run=old
    elif ticks==24:
        run=timing.movement(arm,stock,state,w["ik"]["retarget_q_rad"],goal,24,old["plant_inertia_kg_m2"],prep)
        if (run["trace"][0]["command"]!=old["trace"][0]["command"] or
                set(run["checks"])-set(old["checks"])!={"terminal_joint","terminal_speed"}):
            raise ValueError("Different initial control or gates")
    else:
        raise ValueError("Unregistered clock")
    caps=donor["caps"]
    checks={k:run["checks"][k] for k in old["checks"]}
    checks.update(mass=donor["identity"]["mass_kg"]<=caps["mass_kg"],torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=caps["stress_pa"])
    return dict(passed=all(v is True for v in checks.values()),checks=checks,trace_sha256=run["trace_sha256"],
                torque_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],error_m=run["trace"][-1]["error_m"],
                clipped=run["clipped_commands"],gap_mm=run["min_gap_mm"],
                commissioning_diagnostics={k:v for k,v in run["checks"].items() if k not in old["checks"]})


def audit():
    seq=io.pinned(source.SEQUENCE)
    src=source.prior.replay.source
    donor=io.pinned(src.NOMINAL)
    prep=io.pinned(src.parent.PREP)
    bc,wall=source.sim.source.radial.bc,source.sim.source.transfer.wall
    arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if (wall.properties(arm)!=donor["properties"] or donor["identity"]!=seq["design"] or seq["caps"]!=donor["caps"]
            or seq["payload_kg"]!=timing.loaded.MASS or prep["limits"]!=donor["limits"]):
        raise ValueError("Unmatched plant or limits")
    stock=source.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    dev=[]
    for index,leg in enumerate(seq["legs"]):
        w,=leg["executions"].values()
        if any(d["command_m"]!=w["command_m"] for d in leg["decisions"].values()):
            raise ValueError("Development policies disagree")
        dev.append(dict(id=f"dowel_{index+1}",goal_m=leg["goal_m"],state_sha256=io.digest(w["start"]),
                        command_m=w["command_m"],end_q_rad=w["ik"]["retarget_q_rad"],
                        candidates={ticks:evaluate(w,leg["goal_m"],w["start"],donor,arm,stock,prep,ticks) for ticks in CLOCKS}))
    receipt=decision(dev)
    # No target record participates in the above selection.
    ceramic=io.pinned(CERAMIC)
    p=ceramic["registration"]
    if (p["checkpoint"]!=seq["models_sha256"] or p["selected_design"]!=donor["identity"] or p["caps"]!=donor["caps"]
            or p["start_sha256"]!=io.digest(seq["initial_release"]) or p["payload_kg"]!=seq["payload_kg"]
            or p["limits"]!=prep["limits"] or not p["admission"]["admitted"] or io.digest(p)!=ceramic["registration_sha256"]):
        raise ValueError("Different evaluation task or setup")
    w,=ceramic["witnesses"].values()
    t=receipt["body"]["selected"]
    target=evaluate(w,p["goal_m"],seq["initial_release"],donor,arm,stock,prep,t) if t else None
    return dict(schema="daedalus.frame_timing_transfer.v1",sources=dict((source.SEQUENCE,CERAMIC,src.NOMINAL,src.parent.PREP)),
                design=donor["identity"],model=seq["models_sha256"],caps=seq["caps"],development=dev,decision=receipt,
                transfer_registration=ceramic["registration_sha256"],transfer_goal=p["goal_m"],transfer_command=w["command_m"],
                transfer_16=evaluate(w,p["goal_m"],seq["initial_release"],donor,arm,stock,prep,16),transfer_selected=target,
                scope="Fixed short arm and sealed policies. Development clocks evaluated from matched recorded command starts, "
                "including the achieved 16-tick first-leg endpoint for the second mark. No 24-tick sequential handoff implied. "
                "Retrospective ceramic holdout scoring after decision seal; earlier 16-tick outcome was known. "
                "Position-only synthetic task, no hardware qualification.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
