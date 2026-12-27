"""Static hold requirements along a withheld grating-holder reference, at two loads."""
import math
from . import embodiment_grating_holder_transfer as source
from . import embodiment_detour_loaded_gravity as gravity

io = source.io
ARCHIVE = ("embodiment-grating-holder-transfer-v1.json","628ddc73a5e4d70eb7c1c8bf9e42a0f5c17f9d26c14163607a4fc85925217f0a")


def verdict(sample,limits):
    margins = {k:limit-sample[k] for k,limit in limits.items()}
    if not all(math.isfinite(v) for v in margins.values()):
        raise ValueError("Nonfinite stationary demand")
    return dict(margins=margins,passed=all(v >= 0 for v in margins.values()))


def audit():
    previous = io.pinned(ARCHIVE)
    receipt,p,starts,_,_ = source.prepare()
    target = previous["target"]
    if (io.digest(p) != target["protocol_sha256"] or previous["selection"] != receipt
            or p["payload_kg"] != .150 or p["ticks"] != 64):
        raise ValueError("Different fixture, clock, load or release")
    limits = dict(stress_pa=p["caps"]["stress_pa"],torque_nm=p["caps"]["requested_torque_nm"],
                  displacement_m=p["limits"]["displacement_limit_m"])
    rotor = source.strip.cap.timing.parent.gate.prior.rotor
    beam = rotor.loaded.replay.SCHEDULE.parent.beam.beam
    rows = []
    for (arm,_,state,ident),row in zip(starts,target["rows"],strict=True):
        decision = row["methods"]["isotropic"]
        w = row["executions"][decision["execution"]]
        if (row["start"] != dict(identity=ident,release_sha256=io.digest(state)) or w["run"] is not None
                or decision["status"] != "forecast_withheld" or w["forecast"]["allow"] or w["ik"]["position_status"] != "reached"):
            raise ValueError("Wrong withheld witness")
        props = beam.section(arm)
        elbow, = (i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm")
        end = w["ik"]["retarget_q_rad"]
        controls = {}
        for label,mass in (("loaded",p["payload_kg"]),("empty",0.)):
            stationary = []
            for tick in range(65):
                q,_,_ = rotor.loaded.reference([state["reference_q_rad"],end],[64],tick)
                hold = gravity.static_at(arm,props,elbow,q,mass)
                stationary.append(dict(tick=tick,q_rad=q.tolist(),**hold,**verdict(hold,limits)))
            actual = gravity.static_at(arm,props,elbow,state["q_rad"],mass)
            controls[label] = dict(payload_kg=mass,stationary_knots=stationary,
                                   achieved_start_if_stationary=dict(**actual,**verdict(actual,limits)),
                                   peaks={k:max(stationary,key=lambda s:s[k])["tick"] for k in limits},
                                   all_sampled_holds_pass=all(s["passed"] for s in stationary))
        loaded = controls["loaded"]["stationary_knots"]
        forecast = w["forecast"]
        for tick in (0,64):
            if any(not math.isclose(loaded[tick][k],forecast["samples"][tick][k],rel_tol=1e-10,abs_tol=1e-12) for k in limits):
                raise ValueError("Stationary endpoint disagrees with zero-derivative forecast")
        rows.append(dict(start=row["start"],goal_m=p["selected_goal_m"],ik_sha256=io.digest(w["ik"]),controls=controls,
                         motion_forecast_sha256=io.digest(forecast),motion_governing=forecast["governing"],
                         motion_margins=forecast["margins"],stationary_endpoint_eligible=loaded[-1]["passed"],
                         physical_motion_passed=None))
    return dict(schema="daedalus.grating_gravity_attribution.v1",sources=dict([ARCHIVE]),protocol_sha256=target["protocol_sha256"],
                limits=limits,rows=rows,scope="Each reference pose is analyzed at zero joint velocity and acceleration. "
                "Actual start posture is screened separately. Empty payload is a diagnostic control on the same geometry. "
                "An endpoint holding violation persists under time scaling at fixed pose and load; other IK branches remain untested.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
