"""One simulation of the calibration-corrected radial setpoint on the commissioned AK70."""
import json
import math

import numpy as np
from . import embodiment_drive_calibrated_encoder as study

SOURCE=("embodiment-drive-calibrated-encoder-v1.json",
        "6226e117194817fae70c5d0136368e3836a1826ba3e50d26a0d4dbdd83d3ce5b")
REQUIRED={"position","travel","mass","holding","stress","displacement","nonadjacent_stock"}


def admissible(row):
    ep=row["endpoint"]
    return (row["status"]=="static_pass" and ep is not None and ep["eligible"] and set(ep["checks"])==REQUIRED
            and all(v is True for v in ep["checks"].values()) and row["ik"]["position_status"]=="reached"
            and row["ik"]["within_joint_limits"] and ep["q_rad"]==row["ik"]["retarget_q_rad"])


def report():
    enc=study.enc
    io=enc.io
    static,control=map(io.pinned,(SOURCE,study.transfer.AK70))
    state=study.transfer.release(control)
    c=static["cases"]["ak70"]
    row=c["rows"]["adapted_radial"]
    s,p=static["plan"],control["plan"]
    if (io.digest(s)!=static["plan_sha256"] or s["sources"].get(study.transfer.AK70[0])!=study.transfer.AK70[1]
            or c["design"]!=p["design"] or c["start_sha256"]!=io.digest(state)
            or c["hold_trace"]!=control["commissioning"]["hold"]["run"]["trace_sha256"]
            or c["observed_original_radial"]["trace_sha256"]!=control["run"]["trace_sha256"]
            or any(s[k]!=p[k] for k in ("goal_m","caps","limits","payload_kg"))
            or s["policies"][0]!=p["policy_sha256"] or p["clock_ticks"]!=[64,16,64]
            or not c["admission"]["admitted"] or not control["start_static"]["eligible"]):
        raise ValueError("Unmatched source, state, drive, task or policy")
    refs=study.drive.controls
    plan=dict(sources=dict((SOURCE,study.transfer.AK70)),static_receipt_sha256=static["plan_sha256"],
              design=c["design"],payload_kg=s["payload_kg"],goal_m=s["goal_m"],time_ticks=64,rates_hz=p["rates_hz"],
              caps=p["caps"],limits=p["limits"],calibration=s["calibration_sha256"],policy=p["policy_sha256"],
              scales=s["scales"],frame=s["frame"],observation_local_m=c["observation_local_m"],
              command_m=row["command_m"],release_sha256=c["start_sha256"],hold_trace=c["hold_trace"])
    out=dict(schema="daedalus.calibrated_ak70_replay.v1",plan=plan,plan_sha256=io.digest(plan),
             control=refs.summarize(control["run"],control["checks"]),trial=None,run=None,comparison=None,
             status="withheld_static",scope="Single corrected Cartesian setpoint at movement entry, converted to fixed joint "
             "reference. Joint tracking uses simulated plant state. No distorted sensor feedback during motion, "
             "no continuous sensor robustness or hardware qualification.")
    if not admissible(row):
        return out
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    if any(p["sources"].get(n)!=h for n,h in (src.NOMINAL,src.parent.PREP)):
        raise ValueError("Changed plant sources")
    donor,prep=map(io.pinned,(src.NOMINAL,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),p["section_mm"])
    if geo.properties(arm)!=control["properties"] or prep["limits"]!=p["limits"]:
        raise ValueError("Changed plant or controller")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    q=row["ik"]["retarget_q_rad"]
    run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,q,s["goal_m"],64,p["design"]["inertia_kg_m2"],
                                                               prep,mass=p["payload_kg"])
    enc.comparison.verify_trace(run,state)
    if run["checks"]["completed"] and (run["trace"][-1]["tick"]!=64 or not np.allclose(run["trace"][-1]["reference_q_rad"],q,atol=1e-14,rtol=0)):
        raise ValueError("Wrong movement endpoint or clock")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
    checks.update(mass=row["endpoint"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=s["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=s["caps"]["stress_pa"])
    if set(checks)!=set(control["checks"]):
        raise ValueError("Changed gate roster")
    old=control["run"]["trace"]
    shared=list(zip(old,run["trace"]))
    if not all(a["tick"]==b["tick"] for a,b in shared):
        raise ValueError("Unmatched trace clock")
    delta=dict(command_difference_m=math.dist(row["command_m"],control["command_m"]),
               max_joint_target_difference_rad=max(abs(np.asarray(q)-control["ik"]["retarget_q_rad"])),
               common_ticks=len(shared),max_sampled_joint_position_difference_rad=max(
                   float(max(abs(np.asarray(a["q_rad"])-b["q_rad"]))) for a,b in shared),
               same_trace_sha256=run["trace_sha256"]==control["run"]["trace_sha256"])
    summary=refs.summarize(run,checks)
    out.update(run=run,trial=summary,status=summary["status"],comparison=delta)
    return out


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
