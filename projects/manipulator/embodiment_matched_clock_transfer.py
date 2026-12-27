"""One missing heavy 64-tick original-reset execution, followed by sealed transfer scoring."""
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_task_reset_transfer as split

io,sim=cap.io,cap.sim
TICKS=64


def execute():
    mid,heavy,prep,donor=map(io.pinned,(cap.NOMINAL,cap.previous.CONTROL,cap.source.parent.PREP,cap.source.NOMINAL))
    light=mid["task_protocol"]
    state=cap.verify_release(heavy)
    ident=heavy["identity"]
    if (mid["task_ticks"]!=TICKS or heavy["task"]["run"]["ticks"]!=48 or heavy["limits"]!=light["limits"]
            or heavy["caps"]!=light["caps"] or heavy["target_m"]!=light["goal_m"] or heavy["payload_kg"]!=light["payload_kg"]
            or heavy["rates_hz"]!=[32,256] or io.digest(state)!=heavy["task"]["release_sha256"]):
        raise ValueError("Unmatched development protocol")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.66))
    if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"]:
        raise ValueError("Different development plant")
    registration=dict(sources=dict((cap.NOMINAL,cap.previous.CONTROL,cap.source.parent.PREP,cap.source.NOMINAL,cap.indicator.MODEL)),
                      identity=ident,release_sha256=io.digest(state),old_ticks=48,ticks=TICKS,
                      model_sha256=light["model_sha256"],goal_m=heavy["target_m"],rates_hz=heavy["rates_hz"],
                      payload_kg=heavy["payload_kg"],caps=heavy["caps"],limits=heavy["limits"])
    seal=io.digest(registration)
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    result=cap.previous.attempt(arm,stock,state,registration,prep,donor)
    if (result["release_sha256"]!=registration["release_sha256"] or result["action"]!=heavy["task"]["action"] or
            result["ik"]!=heavy["task"]["ik"] or result["tool_m"]!=heavy["task"]["tool_m"]):
        raise ValueError("Changed policy command or endpoint")
    if result["run"] is not None and (result["run"]["ticks"]!=TICKS or any(
            result["run"]["trace"][0][k]!=v for k,v in state.items()) or
            io.digest(result["run"]["trace"])!=result["assessment"]["trace_sha256"]):
        raise ValueError("Changed closed-loop initial state or trace")
    return dict(protocol=registration,protocol_sha256=seal,result=result)


def compare(trial,root=split.io.choice.ROOT):
    dev=split.development(root)
    registration=trial["protocol"]
    d=dev["rows"]["3.66"]
    if (registration["release_sha256"]!=d["release"] or registration["identity"]!=d["identity"] or
            io.digest(registration)!=trial["protocol_sha256"] or registration["model_sha256"]!=dev["task"]["policy_sha256"]):
        raise ValueError("Unmatched development trial")
    result=trial["result"]
    a=result["assessment"]
    if (registration["ticks"]!=TICKS or dev["rows"]["3.60"]["ticks"]!=TICKS or
            registration["goal_m"]!=dev["task"]["goal_m"] or result["release_sha256"]!=d["release"]):
        raise ValueError("Different task, duration or achieved release")
    heavy=io.pinned(cap.previous.CONTROL)
    release=cap.verify_release(heavy)
    if result["action"]!=heavy["task"]["action"] or result["ik"]!=heavy["task"]["ik"]:
        raise ValueError("Different reference")
    run=result["run"]
    if run is not None and (run["ticks"]!=TICKS or len(run["trace"])!=TICKS+1 or
            any(run["trace"][0][k]!=v for k,v in release.items()) or io.digest(run["trace"])!=run["trace_sha256"]):
        raise ValueError("Different motion or trace")
    witness=cap.previous.parent.replay.guide.mark(registration["goal_m"],result["status"],result["forecast"],run,
                    dict(io.pinned(cap.source.NOMINAL),identity=d["identity"],release=release))
    if a!=witness:
        raise ValueError("Assessment differs from run")
    m=a["metrics"] or {}
    old_trace=d["task_trace"]
    d.update(action=(result["action"] or {}).get("status"),passed=a["passed"],task_trace=a["trace_sha256"],ticks=TICKS,
             metrics=dict(mass_kg=d["identity"]["mass_kg"],requested_nm=m.get("requested_nm"),stress_pa=m.get("stress_pa"),
                          tracking_m=m.get("tracking_m"),task_s=TICKS/32 if result["run"] is not None else None))
    dev["added_trial_protocol_sha256"]=trial["protocol_sha256"]
    dev["replaced_48_tick_trace_sha256"]=old_trace
    contexts=dict(registered=split.BASE,stress_torque_reserve=dict(split.BASE,stress_pa=91700.,requested_nm=3.59),
                  incompatible_reserves=dict(split.BASE,stress_pa=91700.,requested_nm=3.57))
    seals={k:split.seal(dev,c) for k,c in contexts.items()}
    new,relay=[split.io.read(root,r) for r in (split.stations.RESET,split.stations.RELAY)]
    return dict(development=dev,receipts=seals,evaluations={k:split.evaluate(dev,r,new,relay) for k,r in seals.items()},
                evaluation_sources=dict((split.stations.RESET,split.stations.RELAY)))


def audit():
    trial=execute()
    return dict(schema="daedalus.matched_clock_transfer.v1",trial=trial,comparison=compare(trial),
                scope="Original folded reset and indicator fixture for selection; changed yaw reset and relay fixture for scoring. "
                      "All four design/task motions use 64 ticks. Reset and fixture effects remain confounded. No training or full-batch claim.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
