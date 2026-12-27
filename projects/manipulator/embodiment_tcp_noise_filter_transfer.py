"""One causal two-tap tracking-error filter on one separately fixed sensor-noise draw."""
import json
import numpy as np
from . import embodiment_connector_loaded_commission
from . import embodiment_tcp_feedback_noise_trial as prior

io,f,arm_source = prior.io,prior.f,prior.prior
DEVELOPMENT=("embodiment-tcp-feedback-noise-v1.json","85e6d8aa265cec023de2714a29a8302e8e0cc634e5f4a3e23adf8878b2891de2")
EVAL_SEED=8117


def check_filter_trace(run,filtered):
    previous=None
    for row in run["trace"]:
        if row["command"] is None:
            continue
        obs=row["observation"]
        raw=np.asarray(obs["reference_tcp_m"])-obs["measured_tcp_m"]
        if filtered:
            expected=raw if previous is None else .5*(raw+previous)
            if not np.allclose(obs["filtered_tcp_error_m"],expected,atol=1e-14,rtol=0):
                raise ValueError("Filter used a different observation or tick")
        elif "filtered_tcp_error_m" in obs:
            raise ValueError("Unexpected filter in control")
        previous=raw


def report():
    src,dowel=prior.pair.enc.cam.seq.prior.replay.source,prior.pair.enc.cam.seq.prior.static.dowel
    refs=(DEVELOPMENT,prior.pair.AK70_ROWS,arm_source.transfer.AK70,arm_source.CAL,src.NOMINAL,src.parent.PREP)
    old,archive,ctrl,cal,donor,prep=map(io.pinned,refs)
    f.validate(archive)
    state=arm_source.transfer.release(ctrl)
    p,old_plan=ctrl["plan"],old["plan"]
    seed=old_plan["sensor_noise"]["seed"]
    if (io.digest(old_plan)!=old["plan_sha256"] or seed==EVAL_SEED
            or old_plan["sensor_noise"]["sigma_per_axis_m"]!=prior.SIGMA_M
            or old_plan["release_sha256"]!=io.digest(state) or old_plan["reference_sha256"]!=ctrl["run"]["source_reference_sha256"]
            or old_plan["protocol_sha256"]!=archive["plan_sha256"] or old_plan["design"]!=p["design"]):
        raise ValueError("Changed inherited protocol or non-independent evaluation noise")
    model=cal["models"]["sensor_scale_xyz"]
    if io.digest(model["body"])!=old_plan["adapter_sha256"] or old_plan["adapter_sha256"]!=model["sha256"]:
        raise ValueError("Changed sensor calibration")
    rot,_=arm_source.adapter.demo.frame(arm_source.adapter.PLAN["evaluation_frame"])
    sensor=dict(rotation=rot,scale=np.asarray(arm_source.adapter.PLAN["sensor_scale_xyz"]),coeff=np.asarray(model["body"]["coefficients"]))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),p["section_mm"])
    if geo.properties(arm)!=ctrl["properties"] or prep["limits"]!=p["limits"]:
        raise ValueError("Different physical plant")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    noise=np.random.Generator(np.random.PCG64(EVAL_SEED)).normal(0,prior.SIGMA_M,(64,3))
    plan=dict(sources=dict(refs),release_sha256=io.digest(state),goal_m=p["goal_m"],reference_sha256=old_plan["reference_sha256"],
              caps=p["caps"],limits=p["limits"],design=p["design"],policy_sha256=p["policy_sha256"],payload_kg=p["payload_kg"],
              adapter_sha256=model["sha256"],development_seed=seed,evaluation_seed=EVAL_SEED,noise_sha256=io.digest(noise.tolist()),
              generator="PCG64 Gaussian",sigma_per_local_axis_m=prior.SIGMA_M,ticks=64,rates_hz=p["rates_hz"],
              filter="Average current and previous observed reference-minus-TCP errors equally; first tick passes through. "
                     "No filtering of derivative, posture or feedforward. No fitted parameters.")
    seal=io.digest(plan)
    rows={}
    for name,filter_enabled in (("control",False),("filtered",True)):
        run=f.movement(arm,stock,state,ctrl["ik"]["retarget_q_rad"],p["goal_m"],p["design"]["inertia_kg_m2"],prep,sensor,
                       "corrected",noise_local_m=noise,mean_two_tcp_errors=filter_enabled)
        prior.pair.enc.comparison.verify_trace(run,state)
        check_filter_trace(run,filter_enabled)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=plan["reference_sha256"]:
            raise ValueError("Changed reference")
        checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        checks.update(mass=p["design"]["mass_kg"]<=p["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
        if set(checks)!=prior.pair.GATES:
            raise ValueError("Different gate roster")
        rows[name]=dict(summary=arm_source.drive.controls.summarize(run,checks),run=run)
    return dict(schema="daedalus.tcp_noise_filter_transfer.v1",plan=plan,plan_sha256=seal,cases=rows,noise_local_m=noise.tolist(),
                scope="Fixed two-tap mitigation motivated by seed 8111 and evaluated once on seed 8117. Both modes share injected "
                      "noise, drive, achieved release and clock. One reused synthetic task; no robustness probability or hardware estimate.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
