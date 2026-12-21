"""State-matched actuator residuals across the last twelve issued hold commands."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_calibration_signal as previous

fb, access = previous.fb, previous.access
SOURCE = "embodiment-behavior-clone-calibration-signal-v1.json"
SOURCE_SHA = "270b994d46e0c9a8a9074e7d94c19a172f06c59ab53c11c10a673ddbcc4bfc13"


def summarize(samples, names, bound):
    result = {}
    for axis,name in enumerate(names):
        values = np.array([r["applied_minus_static_nm"][axis] for r in samples])
        i = int(np.argmax(abs(values)))
        result[name] = dict(mean_nm=float(values.mean()),rms_nm=float(np.sqrt(np.mean(values**2))),
                            peak_abs_nm=float(abs(values[i])),signed_at_peak_nm=float(values[i]),
                            peak_tick=samples[i]["tick"],above_reference_count=int(sum(abs(values)>bound)))
    return result


def run(mode):
    signal = fb.dynamics.load(SOURCE,SOURCE_SHA)
    src = fb.dynamics.load(previous.SOURCE,signal["source_sha256"])
    pair = fb.dynamics.load(previous.leg.SOURCE,src["source_sha256"])
    catalog = fb.dynamics.load(previous.leg.previous.thin.SOURCE,pair["source_sha256"])
    original = access.loaded.model.source.matched.inputs()[-2]
    arm = access.geometry(original,catalog["sections"])
    ctrl = arm if mode=="matched" else original
    archive = src["cases"][mode]
    stop = signal["cases"][mode]["final_tick"]
    target = np.array(src["target_q_rad"])
    q,v = (np.array(archive["arrival"][k]) for k in ("q_rad","v_rad_s"))
    density = access.loaded.model.source.DENSITY
    delta = access.loaded.model.yaw_delta(arm.link("base_column"),density)
    solve = partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    samples=[]
    for tick in range(stop):
        request = access.loaded.payload.torque(ctrl,q,v,fb.KP*(target-q)-fb.KD*v,None,delta=delta,payload_kg=.25)
        applied = np.clip(request,-10.,10.)
        if tick>=stop-12:
            static = joint_torques(arm,q,density,tip_force_n=.25*gravity_vector())
            samples.append(dict(tick=tick,q_rad=q.tolist(),v_rad_s=v.tolist(),applied_nm=applied.tolist(),
                                static_nm=static.tolist(),applied_minus_static_nm=(applied-static).tolist()))
        for _ in range(4):
            q,v=fb.midpoint_step(arm,q,v,applied,1/192,plant_acceleration=solve)
    site = signal["cases"][mode]["last_issued"]
    if (q.tolist()!=archive["final"]["q_rad"] or v.tolist()!=archive["final"]["v_rad_s"] or
        any(samples[-1][k]!=site[k] for k in ("tick","q_rad","v_rad_s","applied_nm","applied_minus_static_nm"))):
        raise ValueError("Changed hold replay")
    observations=archive["hold"]["trace"][-13:]
    passes=all(s["speed_m_s"]<=.001 and s["position_norm_m"]<=.0005 for s in observations)
    if passes!=archive["verification"]["eligible"] or observations[0]["tick"]!=stop-12:
        raise ValueError("Changed dwell qualification")
    return dict(first_tick=stop-12,end_tick_exclusive=stop,eligible=passes,hold_status=archive["hold"]["termination"],
                samples=samples,summary=summarize(samples,[j.name for j in arm.actuated_joints()],signal["registered_sensor_error_nm"]),
                sensor_readings=None)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("matched","stale"),pool.map(run,("matched","stale")),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_hold_window.v1",source_sha256=SOURCE_SHA,duration_s=.25,
        control_hz=48,plant_hz=192,cases=cases,scope="Twelve equal-duration zero-order-held commands over "
        "the final 250 ms. The thirteen bounding pose observations determine dwell eligibility. Static gravity "
        "is evaluated at each issuing pose on the 2 mm plant with a 250 g TCP point load. The 0.001 Nm "
        "reference is the assumed calibration reading error for shoulder and elbow. These values are "
        "diagnostic command residuals. Sensor data remain unavailable."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
