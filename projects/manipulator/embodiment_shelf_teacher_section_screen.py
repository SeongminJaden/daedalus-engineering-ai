"""Static and prescribed-motion demand for one inward-wall change on the failed shelf leg."""
import json
import numpy as np
from . import embodiment_shelf_teacher_hold as source
from . import embodiment_arch_preparation_sections as sections

SHA = "825a6ac1f044e33288d38da2e2e1442d852ff3b36d93a65421e74b7a08a6babb"
ARCHIVE = source.ARCHIVE.with_name("embodiment-shelf-teacher-section-screen-v1.json")
prior = source.retime.prior
physics = source.retime.physics
digest = prior.source.bc._digest


def replay(arm, site, limits):
    original=site["run"]
    start=original["start"]
    knots=[start["reference_q_rad"],site["ik"]["retarget_q_rad"]]
    refs=[dict(time_s=i/32,reference_q_rad=physics.loaded.reference(knots,[16],i)[0].tolist()) for i in range(17)]
    sim,beam=physics.loaded.phase(arm,np.array(start["q_rad"]),np.array(start["qd_rad_s"]),
                                 knots,[16],site["goal_m"],refs,limits)
    if (digest(sim["trace"])!=original["trace_sha256"] or digest(refs)!=original["references_sha256"]
        or physics.parent.metrics(sim,beam)!=original["metrics"]):
        raise ValueError("Original trace or beam witnesses failed parity")
    return sim["trace"]


def audit():
    src=prior.source.pinned(source.ARCHIVE,SHA)
    site=src["second"]
    short=prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02)
    donor=sections.wall.section_arm(short,(40,80,3.5))
    if (sections.wall.properties(donor)["design_sha256"]!=src["design_sha256"] or site["status"]!="failed"
        or site["command_source"]!="deterministic_gain_one_teacher" or src["payload_kg"]!=physics.loaded.MASS):
        raise ValueError("Unexpected executed design, task or load")
    trace=replay(donor,site,src["limits"])
    motions=[]
    for i,r in enumerate(trace):
        q,v=np.array(r["q_rad"]),np.array(r["qd_rad_s"])
        for side,cmd in (("left",trace[i-1]["command"] if i else None),("right",r["command"])):
            if cmd:
                tau=np.array(cmd["applied_nm"])
                a=physics.loaded.solve(donor,q,v,tau,2700.)
                motions.append((i,side,q,v,a,tau))
    baseline=[dict(index=r["tick"],q_rad=r["q_rad"]) for r in trace]
    cases={}
    beam=physics.loaded.replay.SCHEDULE.parent.beam.beam
    for gauge in (3.5,4.):
        dims=(40,80,gauge)
        arm=sections.wall.section_arm(short,dims)
        props=sections.wall.properties(arm)
        static=sections.evaluate(arm,props,baseline,src)
        elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        samples=[]
        for i,side,q,v,a,applied in motions:
            tau=physics.loaded.payload.torque(arm,q,v,a,src["payload_kg"])
            if gauge==3.5 and not np.allclose(tau,applied,rtol=0,atol=1e-10):
                raise ValueError("Original applied torque failed inverse-dynamics parity")
            response=beam.response(arm,props["beam"],(q,v,a),src["payload_kg"],tau,elbow)
            samples.append(dict(tick=i,side=side,torque_nm=tau.tolist(),peak_abs_torque_nm=float(max(abs(tau))),
                                stress_pa=response["peak_stress_pa"],displacement_m=response["tip_displacement_m"]))
        peaks={k:max(samples,key=lambda s:s[k]) for k in ("peak_abs_torque_nm","stress_pa","displacement_m")}
        physical=dict(torque=peaks["peak_abs_torque_nm"]["peak_abs_torque_nm"]<=src["limits"]["torque_cap_nm"],
                      stress=peaks["stress_pa"]["stress_pa"]<=src["limits"]["stress_limit_pa"],
                      displacement=peaks["displacement_m"]["displacement_m"]<=src["limits"]["displacement_limit_m"],
                      stock=all(r["checks"]["stock"] for r in static),travel=all(r["checks"]["travel"] for r in static),
                      envelope=sections.within_envelope(dims))
        cases[str(gauge)]=dict(properties=props,stationary=static,prescribed_samples=samples,
                               prescribed_peaks=peaks,prescribed_checks=physical)
    return dict(schema="daedalus.shelf_teacher_section_screen.v1",sources={source.ARCHIVE.name:SHA},cases=cases,
                task=src["task"],site=site["site"],source_metrics=site["run"]["metrics"],
                source_trace_sha256=site["run"]["trace_sha256"],source_status=site["status"],
                source_command=site["command_source"],state_samples=[{k:r[k] for k in ("tick","time_s","q_rad","qd_rad_s")} for r in trace],
                limits=src["limits"],payload_kg=src["payload_kg"],envelope_width_height_mm=sections.ENVELOPE_MM,
                revised_tracking=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
