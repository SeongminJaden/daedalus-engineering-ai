"""Adopt a precomputed-table estimate once at command three, or discard a late result."""
import json
from time import perf_counter_ns
import numpy as np
from . import embodiment_behavior_clone_detour_pose_table as lut

SOURCE=("embodiment-behavior-clone-detour-pose-table-v1.json",
        "f29585e1aeb2345d8a42b994d1d76363fa5ca6d3faf5aade088b03c05ba87d39")
HZ=48
INITIAL_MASS=.25


def decide(result,elapsed_ns):
    if not isinstance(elapsed_ns,int) or elapsed_ns<0:
        raise ValueError("Expected nonnegative integer elapsed nanoseconds")
    timely=elapsed_ns*HZ<=1_000_000_000
    return dict(status="adopted" if timely else "discarded_late",
                controller_mass_kg=result["estimate_kg"] if timely else INITIAL_MASS)


def study():
    prev=lut.timing.delayed
    fit=prev.immediate.estimator
    matrix=fit.history.prior.matrix
    matched=matrix.reset.matched
    out=matched.timing.timing.prior.outbound
    fb=out.leg.hold.fb
    read=fb.dynamics.load
    archive=read(*SOURCE)
    evidence=archive["deterministic_evidence"]
    table=evidence["table"]
    if fb.bc._digest(table)!=evidence["table_sha256"]:
        raise ValueError("Table digest mismatch")
    fixed=read(*fit.history.SOURCE)
    original=fixed["run"]
    delayed=read(*lut.timing.SOURCE)
    if delayed["fixed_source_sha256"]!=fit.history.SOURCE[1]:
        raise ValueError("Fixed-control identity differs")
    receipt={}
    def update(q0,v0,applied,q1):
        if receipt:
            raise ValueError("Stale first-interval update")
        start=perf_counter_ns()
        quant=lambda q:(np.rint(q/.0001)*.0001).tolist()
        setup=dict(section_sha256=original["section_sha256"],rigid_properties_sha256=original["rigid_properties_sha256"],
                   point_payload_tool_m=[0.,0.,0.],density_kg_m3=2700.,integrator="explicit-midpoint",plant_hz=192,
                   substeps=4,bin_rad=.0001,grid_origin_rad=0.,q0_rad=quant(q0),v0_rad_s=v0.tolist(),applied_nm=applied)
        observed=quant(q1)
        result=lut.lookup(table,setup,observed)
        elapsed=perf_counter_ns()-start
        action=decide(result,elapsed)
        inputs=dict(q0_rad=setup["q0_rad"],v0_rad_s=setup["v0_rad_s"],applied_nm=applied,q1_rad=observed)
        if fb.bc._digest(inputs)!=evidence["observations_sha256"] or result!=evidence["lookup"]:
            raise ValueError("Registered interval did not reproduce")
        receipt.update(result=result,observations_sha256=evidence["observations_sha256"],elapsed_ns=elapsed,**action)
        return action["controller_mass_kg"]
    run,kinematics,_=matched.run(zero_integral=True,controller_payload_kg=INITIAL_MASS,first_interval_fit=update,fit_delay_ticks=1)
    if (run["initial_state"]!=original["initial_state"] or run["command_reference_sha256"]!=original["command_reference_sha256"]
            or run["motion"]["control_tick_q_rad"][:3]!=original["motion"]["control_tick_q_rad"][:3]
            or run["commands"][2]["update_state"]!=delayed["run"]["commands"][2]["update_state"]
            or any(run["commands"][i]["applied_nm"]!=original["commands"][i]["applied_nm"] for i in (0,1))):
        raise ValueError("Trajectory diverged before adoption")
    fallback=matrix.metrics(original["motion"],original["hold"])
    if fallback!=fixed["comparison"]["underestimate"]:
        raise ValueError("Archived fixed fallback differs")
    rejected=decide(receipt["result"],1_000_000_000//HZ+1)
    if rejected["controller_mass_kg"]!=INITIAL_MASS or rejected["status"]!="discarded_late":
        raise ValueError("Expired estimate could reach the controller")
    if receipt["status"]=="discarded_late" and (run["motion"]!=original["motion"] or run["hold"]!=original["hold"]):
        raise ValueError("Timed-out replay differs from fixed control")
    elapsed=receipt.pop("elapsed_ns")
    return dict(schema="daedalus.bc_detour_table_adoption.v1",measured_timing=dict(live_lookup_ns=elapsed,period_ms=1000/HZ),
        deterministic_evidence=fb.bc.seal(dict(source_sha256=SOURCE[1],table_sha256=evidence["table_sha256"],
        fixed_source_sha256=fit.history.SOURCE[1],delayed_control_sha256=lut.timing.SOURCE[1],
        raw_reference_kinematics_sha256=kinematics,observation_tick=1,update_before_zero_based_command=2,receipt=receipt,run=run,
        timeout_control=dict(**rejected,injected_elapsed_ns=1_000_000_000//HZ+1,reused_verified_fixed_run=True),
        comparison=dict(live_lookup=matrix.metrics(run["motion"],run["hold"]),late_fallback=fallback,
                        delayed_full_fit=delayed["comparison"]["one_tick_delay"],known=fixed["comparison"]["known"]))),
        scope="Use preloaded table at tick 1; time live setup preparation, quantization, compatibility check and "
        "projection. Only a result within one 48 Hz period is adopted at tick 2. No late adoption or retries. "
        "Counterfactual timeout reuses the verified same-state fixed 250 g control. No table generation, transport "
        "or real scheduler timing charged here; a compatible table must exist before motion.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
