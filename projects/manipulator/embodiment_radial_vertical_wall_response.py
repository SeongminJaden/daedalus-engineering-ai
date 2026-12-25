"""Evaluate one 4 mm inward-wall variant at archived 512 Hz replay states and torques."""
import json
import numpy as np
from . import embodiment_radial_vertical_stress_refinement as source

PARENT="aa1aeb42a1c8a16966575fbf44fac85c3dd3652440de987db4a086420fb711c4"
ARCHIVE=source.ARCHIVE.with_name("embodiment-radial-vertical-wall-response-v1.json")
paths=source.previous.source.paths


def evaluate(arm,trace,payload,limits):
    props=paths.transfer.wall.properties(arm)
    beam=source.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    measure=source.timing.physics.schedule.stock_evaluator(arm)
    stock=[]
    samples=[]
    previous=None
    for row in trace:
        q,v=np.array(row["q_rad"]),np.array(row["qd_rad_s"])
        stock.append(measure(row))
        applied=np.array(row["command"]["applied_nm"]) if row["command"] else None
        for side,tau in (("left",previous),("right",applied)):
            if tau is None:
                continue
            a=source.loaded.solve(arm,q,v,tau,2700.)
            r=beam.response(arm,props["beam"],(q,v,a),payload,tau,elbow)
            samples.append(dict(tick=row["tick"],side=side,applied_nm=tau.tolist(),instantaneous_qdd_rad_s2=a.tolist(),
                                stress_pa=r["peak_stress_pa"],displacement_m=r["tip_displacement_m"],
                                projection_error_nm=r["elbow_projection_error_nm"],force_n=r["root_force_n"],moment_nm=r["root_moment_nm"]))
        previous=applied
    peaks={k:max(samples,key=lambda s:s[k]) for k in ("stress_pa","displacement_m")}
    return dict(properties=props,samples=samples,peaks=peaks,stock_sha256=source.timing.digest(stock),
                stock_pair_count=sum(len(s["pairs"]) for s in stock),min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),
                failed_pairs=[dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"],
                checks=dict(stress=peaks["stress_pa"]["stress_pa"]<=limits["stress_limit_pa"],
                            displacement=peaks["displacement_m"]["displacement_m"]<=limits["displacement_limit_m"],
                            stock=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stock)))


def audit():
    src=paths.radial.previous.pinned(source.ARCHIVE,PARENT)
    fine=src["fine"]
    trace=fine["trace"]
    if (len(trace)!=49 or source.timing.digest(trace)!=fine["trace_sha256"] or src["fine_hz"]!=512
            or src["payload_kg"]!=source.loaded.MASS or src["control_hz"]!=32):
        raise ValueError("State, clock or payload mismatch")
    donor=paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02)
    arm=paths.transfer.wall.section_arm(donor,(40,80,3.5))
    if paths.transfer.wall.properties(arm)["design_sha256"]!=src["design_sha256"]:
        raise ValueError("Baseline design mismatch")
    baseline=evaluate(arm,trace,src["payload_kg"],src["limits"])
    expected=[{k:s[k] for k in ("tick","side","stress_pa","displacement_m","projection_error_nm")} for s in baseline["samples"]]
    if expected!=fine["load_samples"] or baseline["stock_sha256"]!=fine["stock_sha256"]:
        raise ValueError("Baseline stress, load timing or stock parity failed")
    variant=paths.transfer.wall.section_arm(arm,(40,80,4))
    candidate=evaluate(variant,trace,src["payload_kg"],src["limits"])
    return dict(schema="daedalus.radial_vertical_wall_response.v1",sources={source.ARCHIVE.name:PARENT},
                **{k:src[k] for k in ("task","model_sha256","handoff","request","decision","limits","payload_kg","control_hz","duration_ticks",
                                      "deadline_s","second_trace_sha256")},sampled_trace_sha256=fine["trace_sha256"],source_plant_hz=512,
                baseline={k:v for k,v in baseline.items() if k!="samples"},candidate=candidate,
                mass_delta_kg=candidate["properties"]["beam"]["mass_kg"]-baseline["properties"]["beam"]["mass_kg"],
                candidate_tracking=None,candidate_closed_loop_torque=None,successor_runs=[],
                scope="Conditional instantaneous accelerations and beam loads at identical saved q, velocity, applied torque and payload")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
