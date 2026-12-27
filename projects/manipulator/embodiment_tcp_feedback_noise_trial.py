"""Single paired sensor-noise trial on the encoder-selected drive and calibration."""
import json
import numpy as np
from . import embodiment_tcp_scale_drive_pair as pair

f,prior,io=pair.feedback,pair.prior,pair.io
SELECTION=("embodiment-tcp-scale-drive-pair-v1.json","a30f78100b379f85ebc8dabf8ce1173dfd546bfd41012dc575774f9f5f1673e2")
SEED=8111
SIGMA_M=.001


def noise_sequence():
    return np.random.Generator(np.random.PCG64(SEED)).normal(0.,SIGMA_M,(64,3))


def report():
    src,dowel=pair.enc.cam.seq.prior.replay.source,pair.enc.cam.seq.prior.static.dowel
    refs=(SELECTION,pair.AK70_ROWS,prior.transfer.AK70,prior.CAL,src.NOMINAL,src.parent.PREP)
    choice,archive,ctrl,cal,donor,prep=map(io.pinned,refs)
    f.validate(archive)
    state=prior.transfer.release(ctrl)
    p,reg=ctrl["plan"],archive["plan"]
    baseline=archive["cases"]["corrected"]
    frozen=cal["models"]["sensor_scale_xyz"]
    if (choice["decisions"]["joint"]["selected"]!=["ak70","corrected"] or choice["plan"]["sources"].get(pair.AK70_ROWS[0])!=pair.AK70_ROWS[1]
            or reg["release_sha256"]!=io.digest(state) or reg["reference_sha256"]!=ctrl["run"]["source_reference_sha256"]
            or p["design"]!=reg["design"] or reg["adapter_sha256"]!=frozen["sha256"] or p["limits"]!=prep["limits"]):
        raise ValueError("Changed joint choice, release or calibration")
    rot,_=prior.adapter.demo.frame(prior.adapter.PLAN["evaluation_frame"])
    sensor=dict(rotation=rot,scale=np.asarray(prior.adapter.PLAN["sensor_scale_xyz"]),coeff=np.asarray(frozen["body"]["coefficients"]))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),p["section_mm"])
    if geo.properties(arm)!=ctrl["properties"]:
        raise ValueError("Different plant")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    draws=noise_sequence()
    plan=dict(sources=dict(refs),choice_sha256=choice["plan_sha256"],protocol_sha256=archive["plan_sha256"],
              sensor_noise=dict(generator="NumPy PCG64 normal",seed=SEED,sigma_per_axis_m=SIGMA_M,
                  mean_m=0,shape=[64,3],time_model="Independent draws across axes and 32 Hz controller ticks; one measurement per tick, actuator held for eight substeps.",
                  injection="Add to scaled local TCP displacement before inverse scale correction on every tick including tick zero; release origin known."),
              noise_sha256=io.digest(draws.tolist()),payload_kg=p["payload_kg"],caps=p["caps"],design=p["design"],
              release_sha256=reg["release_sha256"],reference_sha256=reg["reference_sha256"],adapter_sha256=frozen["sha256"])
    seal=io.digest(plan)
    args=(arm,stock,state,ctrl["ik"]["retarget_q_rad"],p["goal_m"],p["design"]["inertia_kg_m2"],prep,sensor,"corrected")
    clean=f.movement(*args)
    if io.digest(clean)!=io.digest(baseline["run"]):
        raise ValueError("Clean default output differs from the complete archived motion")
    noisy=f.movement(*args,noise_local_m=draws)
    pair.enc.comparison.verify_trace(noisy,state)
    if noisy["checks"]["completed"] and noisy["source_reference_sha256"]!=plan["reference_sha256"]:
        raise ValueError("Changed reference")
    checks={k:v for k,v in noisy["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=p["design"]["mass_kg"]<=p["caps"]["mass_kg"],torque_budget=noisy["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=noisy["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks)!=pair.GATES:
        raise ValueError("Different gates")
    samples=[r for r in noisy["trace"] if r["command"] is not None]
    origin=np.asarray(samples[0]["observation"]["true_tcp_m"])
    for r in samples:
        obs=r["observation"]
        true=np.asarray(obs["true_tcp_m"])
        expected=f.sensor_tcp(origin,true,sensor,"corrected",noise_local_m=draws[r["tick"]])
        if not np.allclose(obs["measured_tcp_m"],expected,rtol=0,atol=1e-14):
            raise ValueError("Noise draw or observation mismatch")
    summary=prior.drive.controls.summarize(noisy,checks)
    summary.update(measured_ticks=len(samples),max_sensor_error_m=max(r["observation"]["sensor_error_m"] for r in samples))
    return dict(schema="daedalus.tcp_feedback_noise.v1",plan=plan,plan_sha256=seal,noise_local_m=draws.tolist(),
                clean=baseline["summary"],verified_full_clean_run_sha256=io.digest(clean),noisy=summary,noisy_run=noisy,
                scope="One fixed synthetic Gaussian sequence on the reused encoder task, without refitting. No stochastic "
                      "failure probability, confidence interval, time-correlated drift or installed sensor characterization.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
